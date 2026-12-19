local L = {}

local KEY = "pact_ledger"
local MARKER = "pact_settled_day"
local KEEP_DAYS = 200

local function k(day)
  return "d" .. day
end

local function day_of(key)
  if type(key) == "number" then return key end
  if type(key) == "string" then
    return tonumber(key:match("^d(%-?%d+)$") or key)
  end
  return nil
end

local function normalize_map(t)
  local out = {}
  for key, v in pairs(t or {}) do
    local d = day_of(key)
    out[d and k(d) or key] = v
  end
  return out
end

local function load()
  local raw = store.get(KEY)
  if not raw then return { days = {}, met = {}, wave = {}, midnight = {} } end
  return {
    days = normalize_map(raw.days),
    met = normalize_map(raw.met),
    wave = normalize_map(raw.wave),
    midnight = normalize_map(raw.midnight),
  }
end

local function save(ledger)
  store.set(KEY, ledger)
end

local function prune(ledger, day)
  for key in pairs(ledger.days) do
    local d = day_of(key)
    if d and d < day - KEEP_DAYS then ledger.days[key] = nil end
  end
  for key in pairs(ledger.met or {}) do
    local d = day_of(key)
    if d and d < day then ledger.met[key] = nil end
  end
  for key in pairs(ledger.wave or {}) do
    local d = day_of(key)
    if d and d < day then ledger.wave[key] = nil end
  end
  for key in pairs(ledger.midnight or {}) do
    local d = day_of(key)
    if d and d < day then ledger.midnight[key] = nil end
  end
end

function L.later(d, h, m, day, hour, minute)
  if d ~= day then return d > day end
  if h ~= hour then return h > hour end
  return (m or 0) > minute
end

function L.reset()
  store.set(KEY, nil)
end

function L.get(day)
  local r = load().days[k(day)]
  if not r then return nil end
  return { v = r.v, h = r.h, m = r.m, done = r.done }
end

function L.mark(day, v, hour, minute)
  local ledger = load()
  prune(ledger, day)
  ledger.days[k(day)] = { v = v, h = hour or 0, m = minute or 0, done = true }
  save(ledger)
end

function L.mark_break(day, hour, minute, done)
  local ledger = load()
  local r = ledger.days[k(day)]
  if r and r.v == "break" then return false end
  prune(ledger, day)
  ledger.days[k(day)] = { v = "break", h = hour, m = minute, done = done and true or nil }
  save(ledger)
  return true
end

function L.set_met(day, hour, minute)
  local ledger = load()
  ledger.met[k(day)] = { h = hour, m = minute }
  save(ledger)
end

function L.met(day)
  local r = load().met[k(day)]
  return r and r.h or nil
end

function L.wave_sample(day, fighting, skipped)
  local ledger = load()
  local dk = k(day)
  local w = ledger.wave[dk]
  if not w then
    w = { f = 0, n = 0, skip = false }
    ledger.wave[dk] = w
  end
  w.n = w.n + 1
  if fighting then w.f = w.f + 1 end
  if skipped and skipped > 0 then w.skip = true end
  save(ledger)
end

function L.all_day_wave(day)
  local w = load().wave[k(day)]
  return w ~= nil and w.n >= 24 and w.f == w.n and not w.skip
end

function L.mark_midnight(day, hour, minute)
  local ledger = load()
  ledger.midnight = ledger.midnight or {}
  ledger.midnight[k(day)] = { h = hour, m = minute }
  save(ledger)
end

function L.midnight_done(day)
  local ledger = store.get(KEY)
  if ledger and ledger.midnight and (ledger.midnight[k(day)] or ledger.midnight[day]) then return true end
  return nil
end

function L.last_judged()
  local last
  for key in pairs(load().days) do
    local day = day_of(key)
    if day and (not last or day > last) then last = day end
  end
  return last
end

function L.streaks()
  local days = load().days
  local day = L.last_judged()
  while day and days[k(day)] and days[k(day)].v == "pass" do
    day = day - 1
  end
  local kind = day and days[k(day)] and days[k(day)].v or nil
  local keep, brk = 0, 0
  while day and days[k(day)] do
    local v = days[k(day)].v
    if v == kind then
      if v == "keep" then keep = keep + 1 else brk = brk + 1 end
    elseif v ~= "pass" then
      break
    end
    day = day - 1
  end
  return { keep = keep, brk = brk }
end

function L.truncate(day, hour, minute)
  local raw = store.get(KEY)
  if not raw then return 0 end
  local ledger = {
    days = normalize_map(raw.days),
    met = normalize_map(raw.met),
    wave = normalize_map(raw.wave),
    midnight = normalize_map(raw.midnight),
  }
  local n = 0
  for key, r in pairs(ledger.days) do
    local d = day_of(key)
    if d and L.later(d, r.h, r.m, day, hour, minute) then
      ledger.days[key] = nil
      n = n + 1
    end
  end
  for key, t in pairs(ledger.met or {}) do
    local d = day_of(key)
    if d and L.later(d, t.h, t.m, day, hour, minute) then
      ledger.met[key] = nil
      n = n + 1
    end
  end
  for key in pairs(ledger.wave or {}) do
    local d = day_of(key)
    if d and (d > day or (d == day and hour == 0)) then ledger.wave[key] = nil end
  end
  for key, t in pairs(ledger.midnight or {}) do
    local d = day_of(key)
    if d and L.later(d, t.h, t.m, day, hour, minute) then ledger.midnight[key] = nil end
  end
  save(ledger)
  return n
end

function L.mark_skipped(from_day, to_day)
  for d = from_day, to_day do
    L.mark(d, "pass", 0, 0)
  end
end

function L.marker()
  return counter.get(MARKER)
end

function L.set_marker(day)
  counter.set(MARKER, day)
end

return L
