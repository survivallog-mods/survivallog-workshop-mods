local S = {}

local T = require("pact.tables")
local L = require("pact.ledger")
local St = require("pact.state")
local C = require("pact.contracts")
local J = require("pact.judge")
local Caps = require("pact.caps")

local HIT_DIMS = { "morale", "stamina", "satiety" }
local FLOOR = 30
local MAX_DROPS = 5
local MAX_SUM = 50
local HINT_MAX = 3
local ZERO = { up = 0, down = 0 }

local pending = {}
local ops, drops, shown = 0, 0, 0
local rates, spent = {}, {}
local cleaned_day = -1

function S._reset()
  pending, ops, drops, shown, rates, spent, cleaned_day = {}, 0, 0, 0, {}, {}, -1
end

function S.begin_event()
  ops, drops, shown, spent = 0, 0, 0, {}
end

local function left()
  return 3 - ops
end

local function add_buff(key)
  local a = actor.player()
  if buff.has(a, key) then return true end
  if left() <= 0 then return false end
  ops = ops + 1
  return buff.add(a, key)
end

local function remove_buff(key)
  local a = actor.player()
  if not buff.has(a, key) then return true end
  if left() <= 0 then return false end
  ops = ops + 1
  buff.remove(a, key)
  return true
end

local function show(key, ...)
  shown = shown + 1
  hint.show(key, ...)
end

local function say(hour, key, ...)
  if hour >= 1 then
    show(key, ...)
  else
    pending[#pending + 1] = { key, ... }
  end
end

function S.flush_hints(hour)
  if hour < 1 then return end
  local rest, room = {}, HINT_MAX - shown
  for i, args in ipairs(pending) do
    if i <= room then
      show(table.unpack(args))
    else
      rest[#rest + 1] = args
    end
  end
  pending = rest
end

local function add_attr(name, delta)
  local sum = spent[name] or 0
  delta = delta < 0 and math.max(delta, -MAX_SUM - sum) or math.min(delta, MAX_SUM - sum)
  if delta == 0 then return end
  spent[name] = sum + delta
  drops = drops + 1
  attr.add(actor.player(), name, delta)
end

local function drop_attr(name, delta)
  if drops >= MAX_DROPS - 1 then return end
  local a = actor.player()
  local cur = attr.get(a, name)
  local room = math.floor(cur) - FLOOR
  local want = math.min(-delta, room)
  if want < 1 then return end
  local rate = rates[name]
  if rate then
    local step = math.min(math.ceil(want / rate), math.floor(room / rate))
    if step > 0 then add_attr(name, -step) end
  else
    local probe = math.max(1, math.floor(want / 3))
    add_attr(name, -probe)
    local lost = cur - attr.get(a, name)
    rate = math.max(lost / probe, 0.5)
    rates[name] = rate
    cur = attr.get(a, name)
    local left = math.floor((cur - FLOOR) / rate)
    if want - lost > 0 and left > 0 and drops < MAX_DROPS - 1 then
      add_attr(name, -math.min(math.ceil((want - lost) / rate), left))
    end
  end
  cur = attr.get(a, name)
  if cur < FLOOR then add_attr(name, math.ceil(FLOOR - cur)) end
end

local function hit_attrs(btier, diff)
  local hit = T.attr_hit(btier, diff)
  for _, name in ipairs(HIT_DIMS) do
    if hit[name] then drop_attr(name, hit[name]) end
  end
end

local function align()
  local streaks = L.streaks()
  local want_ward, want_backlash
  if streaks.brk > 0 then
    want_backlash = T.backlash_key(T.break_tier_of(streaks.brk))
  elseif streaks.keep >= 1 then
    want_ward = T.ward_key(T.tier_of(streaks.keep))
  end
  for tier = 1, 5 do
    local ward, backlash = T.ward_key(tier), T.backlash_key(tier)
    if ward ~= want_ward then remove_buff(ward) end
    if backlash ~= want_backlash then remove_buff(backlash) end
  end
  if want_ward then add_buff(want_ward) end
  if want_backlash then add_buff(want_backlash) end
end

local function punish(key, day, hour, text_key, item_ref, id)
  local diff = C.DIFF[key]
  local streak = L.streaks().brk
  local btier = T.break_tier_of(streak)
  hit_attrs(btier, diff)
  St.apply_cap(id, "loss", T.cap_loss(btier, diff))
  local label = item_ref and name.get("item", item_ref) or nil
  if label then
    say(hour, text_key, label, streak)
  else
    say(hour, text_key, streak)
  end
  St.push_log("break", day, btier, item_ref)
end

function S.on_violation(key, day, hour, text_key, item_ref)
  if not St.is_active() then return end
  local minute = time.minute()
  local again = T.again_hit(C.DIFF[key])
  if not L.mark_break(day, hour, minute) then
    drop_attr("morale", -again)
    say(hour, "brk_again", again)
    return
  end
  punish(key, day, hour, text_key, item_ref, "s" .. day .. ":" .. hour .. ":" .. minute)
  align()
end

function S.on_met(key, day, hour)
  local s = St.get()
  if s and s.st ~= "voided" and s.contract == key and C.MODE[key] == "eod" then
    L.set_met(day, hour, time.minute())
  end
end

local function has_log(kind, day)
  for _, entry in ipairs(St.get().log) do
    if entry.kind == kind and entry.d == day then return true end
  end
  return false
end

local function reward(day)
  local s = St.get()
  local key, diff = s.contract, C.DIFF[s.contract]
  local keep = L.streaks().keep
  local tier, before = T.tier_of(keep), T.tier_of(keep - 1)
  local fresh = not has_log("keep", day)
  inv.add(T.tonic_key(tier, diff), 1, { drop = true })
  local mats = T.materials(tier, diff)
  for _ = 1, mats.common do inv.add(T.COMMON[math.random(#T.COMMON)], 1) end
  for _ = 1, mats.mid do inv.add(T.MID[math.random(#T.MID)], 1) end
  St.apply_cap("g" .. (day + 1), "gain", T.cap_gain(tier))
  local milestone = T.milestone(tier)
  if milestone and (not s.unlocked[milestone] or not fresh) then
    recipe.unlock("recipe:pact_" .. milestone .. "_recipe")
    if not s.unlocked[milestone] then
      St.mark_unlocked(milestone)
      pending[#pending + 1] = { "unlock_" .. milestone }
      St.push_log("unlock", day, tier)
    end
  end
  if fresh then
    if tier > before then pending[#pending + 1] = { "tier_up", tier } end
    pending[#pending + 1] = { "keep_day", keep, tier }
    St.push_log("keep", day, keep)
  end
  local best = profile.get("best_" .. key) or 0
  if keep > best then profile.set("best_" .. key, keep) end
end

function S.on_day_start(day)
  if not St.is_active() then return end
  if day <= L.marker() then return end
  local s = St.get()
  local y = day - 1
  if y < (s.active_day or 1) and L.last_judged() == nil then
    L.set_marker(day)
    return
  end
  local key = s.contract
  local diff = C.DIFF[key]
  local last = L.last_judged()
  if last and y > last + 1 then
    L.mark_skipped(last + 1, y)
  end
  local r = L.get(y)
  local fresh = r == nil
  if fresh then
    local verdict = "keep"
    if C.MODE[key] == "eod" then
      verdict = J.at_eod(key, L.met(y) ~= nil, L.all_day_wave(y))
    end
    if verdict == "break" then
      L.mark_break(y, 0, time.minute(), true)
    else
      L.mark(y, verdict, 0)
    end
    r = L.get(y)
  end
  if r.v == "keep" then
    reward(y)
  elseif r.v == "break" and r.done then
    local loss = T.cap_loss(T.break_tier_of(L.streaks().brk), diff)
    if fresh then
      punish(key, y, 0, J.text_key(key, "eod"), nil, "e" .. y)
    else
      hit_attrs(T.break_tier_of(L.streaks().brk), diff)
      St.apply_cap("e" .. y, "loss", loss)
    end
  end
  L.set_marker(day)
  align()
end

function S.midnight_check(today)
  if not St.is_active() or St.get().contract ~= "nomidnight" then return end
  if L.get(today) or L.midnight_done(today) then return end
  local w = wave.get()
  local fighting = w ~= nil and (w.state == "fighting" or w.state == "charge")
  local sleeping = actor.state(actor.player()).sleeping
  if J.midnight_verdict("nomidnight", sleeping, fighting) == "banned" then
    S.on_violation("nomidnight", today, 0, "brk_awake")
  end
  L.mark_midnight(today, 0, time.minute())
end

function S.note_built(furniture_id)
  if St.is_active() and type(furniture_id) == "number" then
    St.set_seen(furniture_id, furniture.count(furniture_id))
  end
end

function S.poll_defense(today)
  if not St.is_active() or St.get().contract ~= "nodefense" then return end
  local extra = 0
  for _, id in ipairs(C.DEFENSE) do
    local n = furniture.count(id)
    local seen = St.seen(id)
    if seen and n > seen then extra = extra + (n - seen) end
    St.set_seen(id, n)
  end
  if extra > 0 then S.on_violation("nodefense", today, time.hour(), "brk_build") end
end

function S.void_now(day)
  if not St.void(day) then return false end
  local s = St.get()
  local depth = -T.void_cap(C.DIFF[s.contract])
  St.apply_cap("void", "void", depth)
  for tier = 1, 5 do
    remove_buff(T.ward_key(tier))
    remove_buff(T.backlash_key(tier))
  end
  add_buff("buff:pact_brand_1")
  show("voided")
  St.push_log("void", day)
  Caps.sync(left(), s.cap)
  return true
end

function S.reconcile(today, hour)
  if St.on_day_start(today, time.phase()) then L.set_marker(today) end
  local s = St.get()
  if not St.is_active() then
    pending = {}
    if s and s.st == "voided" then
      Caps.sync(left(), s.cap)
    elseif not s and cleaned_day ~= today then
      cleaned_day = today
      Caps.sync(left(), ZERO)
    end
    return
  end
  if s.active_day and L.marker() < s.active_day then L.set_marker(s.active_day) end
  if L.marker() < today then S.on_day_start(today) end
  if hour == 0 then S.midnight_check(today) end
  align()
  Caps.sync(left(), St.get().cap)
  S.flush_hints(hour)
end

return S
