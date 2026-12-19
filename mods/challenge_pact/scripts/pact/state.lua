local St = {}

local L = require("pact.ledger")
local Caps = require("pact.caps")

local KEY = "pact_state"
local PROMPT = "pact_prompt"
local LOG_MAX = 20
local KEEP_DAYS = 150

local function blank()
  return { cap = { up = 0, down = 0 }, caps = {}, unlocked = {}, log = {}, seen = {} }
end

local function load()
  return store.get(KEY) or blank()
end

local function save(s)
  store.set(KEY, s)
end

function St.get()
  return store.get(KEY)
end

local function fk(id)
  return "f" .. tostring(id)
end

function St.migrate()
  local s = St.get()
  if not s then return end
  local dirty = false
  if not s.caps then
    local cap = s.cap or {}
    s.cap = { up = cap.up or 0, down = cap.down or 0 }
    s.caps = { { k = "base", up = s.cap.up, down = s.cap.down } }
    dirty = true
  end
  if s.seen then
    local next_seen, seen_dirty = {}, false
    for key, n in pairs(s.seen) do
      if type(key) ~= "string" then
        next_seen[fk(key)] = n
        seen_dirty = true
      else
        next_seen[key] = n
      end
    end
    if seen_dirty then
      s.seen = next_seen
      dirty = true
    end
  end
  if dirty then save(s) end
end

function St.in_window_period()
  return time.phase() == "pre" or time.day() <= 1
end

function St.sign(key)
  local s = St.get()
  if s and s.contract and s.st ~= "window" then return false end
  if not (s and s.st == "window") and not St.in_window_period() then return false end
  s = load()
  s.contract = key
  s.sign_phase = time.phase()
  s.sign_day = time.day()
  if s.sign_phase == "post" then
    s.st = "active"
    s.active_day = s.sign_day
  else
    s.st = "window"
  end
  save(s)
  return true
end

function St.in_window()
  local s = St.get()
  return not s or not s.contract or s.st == "window"
end

function St.is_active()
  local s = St.get()
  return s ~= nil and s.st == "active"
end

function St.on_day_start(today, phase)
  local s = St.get()
  phase = phase or time.phase()
  if not s or s.st ~= "window" then return false end
  if phase == "pre" and today <= (s.sign_day or 0) then return false end
  if s.sign_phase == "post" and today <= (s.sign_day or 0) then return false end
  s.st = "active"
  s.active_day = today
  save(s)
  return true
end

function St.void(day)
  local s = St.get()
  if not s or s.st ~= "active" then return false end
  s.st = "voided"
  s.void_at = { d = day, h = time.hour(), m = time.minute() }
  save(s)
  return true
end

function St.drop()
  local s = St.get()
  if not s or s.st ~= "window" then return false end
  store.set(KEY, nil)
  return true
end

function St.push_log(kind, day, n, item)
  local s = load()
  table.insert(s.log, 1, {
    kind = kind, d = day, n = n, item = item,
    wd = time.day(), wh = time.hour(), wm = time.minute(),
  })
  while #s.log > LOG_MAX do
    table.remove(s.log)
  end
  save(s)
end

local function live_caps()
  local a = actor.player()
  return { satiety = attr.max(a, "satiety"), morale = attr.max(a, "morale"), stamina = attr.max(a, "stamina") }
end

local function replay(entries)
  local cap = { up = 0, down = 0 }
  local now = live_caps()
  for _, e in ipairs(entries) do
    if e.k == "base" then
      cap = { up = e.up, down = e.down }
    elseif e.k == "gain" then
      cap = Caps.reward(cap, e.n)
    elseif e.k == "void" then
      cap = Caps.voided(cap, e.n, now)
    else
      cap = Caps.penalty(cap, e.n, now)
    end
  end
  return cap
end

local function compact(s, day)
  local cut = 0
  for i, e in ipairs(s.caps) do
    if e.k ~= "base" and e.d < day - KEEP_DAYS then cut = i end
  end
  if cut == 0 then return end
  local head, tail = {}, { { k = "base" } }
  for i, e in ipairs(s.caps) do
    if e.k == "base" or i <= cut then head[#head + 1] = e else tail[#tail + 1] = e end
  end
  local base = replay(head)
  tail[1].up, tail[1].down = base.up, base.down
  s.caps = tail
end

function St.apply_cap(id, kind, n)
  local s = load()
  for _, e in ipairs(s.caps) do
    if e.id == id then return end
  end
  s.caps[#s.caps + 1] = { id = id, k = kind, n = n, d = time.day(), h = time.hour(), m = time.minute() }
  compact(s, time.day())
  s.cap = replay(s.caps)
  save(s)
end

function St.rollback(today, hour, minute)
  local s = St.get()
  if not s then return end
  local v = s.void_at
  if s.st == "voided" and v and L.later(v.d, v.h, v.m, today, hour, minute) then
    s.st, s.void_at = "active", nil
  end
  local log, caps = {}, {}
  for _, e in ipairs(s.log) do
    if not L.later(e.wd or e.d, e.wh or 0, e.wm, today, hour, minute) then log[#log + 1] = e end
  end
  for _, e in ipairs(s.caps or {}) do
    if e.k == "base" or not L.later(e.d, e.h, e.m, today, hour, minute) then caps[#caps + 1] = e end
  end
  s.log, s.caps, s.cap = log, caps, replay(caps)
  save(s)
end

function St.reset_round()
  store.set(KEY, nil)
  store.set(PROMPT, nil)
end

function St.detect_round(day, hour, minute, phase)
  local s = St.get()
  local running = s ~= nil and (s.st == "active" or s.st == "voided")
  local last = L.last_judged()
  local r = last and L.get(last) or nil
  local behind = (last or 0) > day or L.marker() > day or (last == day and r ~= nil and r.done == true)
  if running and behind and (phase == "pre" or day <= 1) then
    St.reset_round()
    L.reset()
    St.request_open()
    return true
  end
  return false
end

function St.mark_unlocked(key)
  local s = load()
  s.unlocked[key] = true
  save(s)
end

function St.seen(id)
  local s = St.get()
  if not s or not s.seen then return nil end
  return s.seen[fk(id)] or s.seen[id]
end

function St.set_seen(id, n)
  local s = load()
  s.seen[fk(id)] = n
  s.seen[id] = nil
  save(s)
end

function St.request_open()
  store.set(PROMPT, { open = true })
end

function St.set_prompted()
  store.set(PROMPT, { prompted = true })
end

function St.take_open()
  if not (store.get(PROMPT) or {}).open then return false end
  St.set_prompted()
  return true
end

return St
