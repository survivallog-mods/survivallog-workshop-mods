local W = {}

local C = require("pact.contracts")
local T = require("pact.tables")
local L = require("pact.ledger")
local St = require("pact.state")
local S = require("pact.settlement")
local Caps = require("pact.caps")
local Q = require("pact.quickref")
local Widget = require("pact.widget")

local ST_CODE = { window = 1, active = 2, voided = 3 }
local KIND = { keep = 1, ["break"] = 2, tier = 3, unlock = 4, void = 5, sign = 6, pass = 7 }
local DEFER = { goout = true, nomidnight = true }
local DEFAULT_PICK = C.index("teetotal")
local LOG_ROWS = 10

local sel = DEFAULT_PICK

function W._reset()
  sel = DEFAULT_PICK
end

local function signed(n)
  return (n >= 0 and "+" or "") .. n
end

local function caps_now()
  local a = actor.player()
  return { satiety = attr.max(a, "satiety"), morale = attr.max(a, "morale"), stamina = attr.max(a, "stamina") }
end

local function log_rows(log)
  local rows = {}
  for i, entry in ipairs(log) do
    if i > LOG_ROWS then break end
    local k = KIND[entry.kind] or 0
    rows[i] = {
      day = (entry.d or 0) + 1,
      k = k,
      n = entry.n or 0,
      tiered = (k >= 2 and k <= 4) and 1 or 0,
      item_name = entry.item and (name.get("item", entry.item) or tostring(entry.item)) or "",
      has_item = entry.item and 1 or 0,
    }
  end
  return rows
end

local function pack_pairs(items)
  local rows = {}
  for i = 1, #items, 2 do
    local a, b = items[i], items[i + 1]
    local row = { item = a.item, count = a.count, has2 = b and 1 or 0 }
    if b then
      row.item2, row.count2 = b.item, b.count
    end
    rows[#rows + 1] = row
  end
  return rows
end

local function fill_quickref(win, key)
  local r = Q.build(key)
  local banned, allowed = {}, {}
  local numbers = {
    qr = r and 1 or 0, list_mode = 0, more_b = 0, more_a = 0,
    cnt_b = 0, cnt_a = 0, done = -1, ban_mode = 0, drink_mode = 0, empty = 0,
  }
  if r and r.todo then
    banned = pack_pairs(r.todo)
    numbers.list_mode, numbers.more_b, numbers.drink_mode = 1, r.more_todo, 1
    numbers.cnt_b = #r.todo + r.more_todo
    numbers.done = r.done and 1 or 0
  elseif r then
    local total = #r.banned + #r.allowed + r.more_banned + r.more_allowed
    if total == 0 then
      numbers.empty = 1
    else
      banned, allowed = pack_pairs(r.banned), pack_pairs(r.allowed)
      numbers.list_mode, numbers.ban_mode = 1, 1
      numbers.more_b, numbers.more_a = r.more_banned, r.more_allowed
      numbers.cnt_b = #r.banned + r.more_banned
      numbers.cnt_a = #r.allowed + r.more_allowed
    end
  end
  ui.set(win, "banned", banned)
  ui.set(win, "allowed", allowed)
  for name, value in pairs(numbers) do
    ui.set(win, name, value)
  end
end

local function fill_panel(win)
  local s = St.get()
  local st = s and ST_CODE[s.st] or 0
  if not ui.set(win, "st", st) then return end
  local live = (st == 1 or st == 2) and 1 or 0
  ui.set(win, "live", live)
  ui.set(win, "can_sign", st == 0 and St.in_window_period() and 1 or 0)
  ui.set(win, "ck", s and C.index(s.contract) or 0)
  local logs = log_rows(s and s.log or {})
  ui.set(win, "log", logs)
  ui.set(win, "log_cnt", #logs)
  ui.set(win, "best", (s and profile.get("best_" .. s.contract)) or 0)
  fill_quickref(win, s and s.contract)
  if live == 0 then
    for _, name in ipairs({ "tier", "bt", "brk", "next", "today" }) do
      ui.set(win, name, 0)
    end
    return
  end
  local key, diff = s.contract, C.DIFF[s.contract]
  local streaks = L.streaks()
  local tier = T.tier_of(streaks.keep)
  local today = 1
  local record = L.get(time.day())
  if record and record.v == "break" then today = 2 end
  local bt = T.break_tier_of(streaks.brk + (today == 2 and 0 or 1))
  local p = T.potion(tier, diff)
  local mats = T.materials(tier, diff)
  local hit = T.attr_hit(bt, diff)
  local next = 0
  if tier < 5 then next = T.TIER_START[tier + 1] - streaks.keep end
  local cap = s.cap
  local values = {
    tier = tier, bt = bt, keep = streaks.keep, brk = streaks.brk, today = today, next = next,
    cap_s = signed(cap.up - cap.down), cap_m = signed(cap.up - cap.down),
    cap_t = signed(cap.up - cap.down), cap_v = signed(cap.up),
    p1 = p.morale, p2 = p.stamina, p3 = p.satiety or 0, p4 = p.vitality or 0,
    m_c = mats.common, m_m = mats.mid, mats = tier >= 2 and 1 or 0,
    capg = T.cap_gain(tier), gain = T.cap_gain(tier) > 0 and 1 or 0,
    h1 = hit.morale, h2 = hit.stamina or 0, h3 = hit.satiety or 0,
    capl = T.cap_loss(bt, diff), again = T.again_hit(diff),
  }
  for name, value in pairs(values) do
    ui.set(win, name, value)
  end
end

local function sign_data(pick)
  local key = C.key(pick)
  return { pick = pick, diff = C.DIFF[key], defer = DEFER[key] and 1 or 0 }
end

local function set_sign(win, pick)
  local d = sign_data(pick)
  ui.set(win, "pick", d.pick)
  ui.set(win, "diff", d.diff)
  ui.set(win, "defer", d.defer)
end

function W.open_sign(pick)
  sel = pick or DEFAULT_PICK
  return ui.open("pact_sign", sign_data(sel))
end

function W.on_ui(e)
  local win = e.win
  if win == "pact_sign" then
    if e.open then
      set_sign(win, sel)
    elseif type(e.node) == "string" and e.node:sub(1, 5) == "pick_" then
      sel = C.index(e.node:sub(6))
      set_sign(win, sel)
    elseif e.node == "sign" then
      if St.sign(C.key(sel)) then
        if St.is_active() then
          L.set_marker(time.day())
          Widget.open()
        end
        ui.close(win)
        fill_panel("pact_panel")
      end
    elseif e.node == "later" then
      St.set_prompted()
      ui.close(win)
    end
  elseif win == "pact_panel" then
    if e.open or e.node == "refresh" then
      fill_panel(win)
    elseif e.node == "void" then
      local s = St.get()
      local target = Caps.voided(s.cap, -T.void_cap(C.DIFF[s.contract]), caps_now())
      ui.open("pact_void_confirm", { depth = target.down - s.cap.down })
    elseif e.node == "swap" then
      W.open_sign(C.index(St.get().contract))
    elseif e.node == "drop" then
      St.drop()
      ui.close(win)
    elseif e.node == "sign_entry" then
      W.open_sign()
    end
  elseif win == "pact_void_confirm" then
    if e.node == "void_yes" then
      S.begin_event()
      S.void_now(time.day())
      ui.close(win)
      ui.close("pact_panel")
      ui.close("pact_widget")
    elseif e.node == "void_no" then
      ui.close(win)
    end
  end
end

return W
