local sandbox_reset, sandbox_fire = reset, fire
local context, ops, timers = nil, {}, {}

local function over(name, limit)
  if not context then return false end
  ops[name] = (ops[name] or 0) + 1
  return ops[name] > limit
end

local function rec(name, ...)
  local list = calls[name] or {}
  calls[name] = list
  list[#list + 1] = { ... }
end

local function is_int(n)
  return type(n) == "number" and n == n and n ~= math.huge and n ~= -math.huge and n == math.floor(n)
end

function reset()
  sandbox_reset()
  stub.money, stub.given = 0, 0
  timers = {}
end

local function run(kind, fn, ...)
  context, ops = kind, {}
  local r = table.pack(pcall(fn, ...))
  context = nil
  if not r[1] then error(r[2], 0) end
  return table.unpack(r, 2, r.n)
end

function act(fn, ...) return run("act", fn, ...) end

function timed(fn, ...) return run("timed", fn, ...) end

function fire(name, e) return run("fire", sandbox_fire, name, e) end

player.money = function() return stub.money end

local function attempt(name, n)
  if not is_int(n) or n < 1 or n > 100000 then error("money: bad amount", 3) end
  if over("money", 4) then error("money limit 4", 3) end
  if context ~= "act" then return nil, "blocked" end
  rec(name, n)
  return true
end

money = {
  pay = function(n)
    local ok, why = attempt("money.pay", n)
    if not ok then return nil, why end
    if n > stub.money then return nil, "not_enough" end
    stub.money = stub.money - n
    return true
  end,
  give = function(n)
    local ok, why = attempt("money.give", n)
    if not ok then return nil, why end
    if stub.given + n > 200000 then return nil, "blocked" end
    stub.money, stub.given = stub.money + n, stub.given + n
    return true
  end,
  give_left = function() return 200000 - stub.given end,
}

ui.after = function(win, ms, tag)
  if not is_int(ms) or ms < 16 or ms > 10000 then error("ui.after: bad ms", 2) end
  if over("after", 8) then error("ui.after limit 8", 2) end
  if context ~= "act" and context ~= "timed" then return nil, "blocked" end
  if #timers >= 16 then return nil, "blocked" end
  timers[#timers + 1] = { win = win, tag = tag }
  rec("ui.after", win, ms, tag)
  return true
end

function tick()
  local t = table.remove(timers, 1)
  if not t then return false end
  timed(on_ui_hook, { win = t.win, node = t.tag, timer = true })
  return true
end

function pending_count() return #timers end

function run_timers()
  local n = 0
  while tick() do
    n = n + 1
    if n > 1000 then
      timers = {}
      error("run_timers: too many ticks", 2)
    end
  end
  return n
end

function click(node) return act(on_ui_hook, { win = "slot_machine", node = node }) end

function open_window()
  timers = {}
  return act(on_ui_hook, { win = "slot_machine", open = true })
end

on_ui_hook = function(e) return require("slot_machine").on_ui(e) end

function last_set(win, path)
  for i = #stub.ui_set, 1, -1 do
    local set = stub.ui_set[i]
    if set[1] == win and set[2] == path then return set[3] end
  end
end

ui.play = function(win, preset, options)
  rec("ui.play", win, preset, options)
  return true
end

sound.play = function(key)
  rec("sound.play", key)
  return true
end

local real_set = ui.set
ui.set = function(win, path, value)
  if path == "art" then check_canvas_ops(value) end
  return real_set(win, path, value)
end

local C = require("slots.cabinet")
local T, edge = require("slots.table"), 0
local first = {}
for i = 1, 6 do
  first[i], edge = edge, edge + T.TRIPLE_W[i]
end
ROLL = { xo = first[1], melon = first[2], grape = first[3], banana = first[4], apple = first[5], berry = first[6], pair = edge + 1, lose = 9999 }

function art_ops()
  return last_set("slot_machine", "art") or {}
end

function at_line(i)
  for _, op in ipairs(art_ops()) do
    if op.op == "icon" and op.y == C.PAY_Y - C.SIZE / 2 and op.x == C.WIN.x + (i - 1) * C.WIN.gap + (C.WIN.w - C.SIZE) / 2 then
      return op.icon
    end
  end
end

function payline() return { at_line(1), at_line(2), at_line(3) } end

function art_count(kind, same)
  local n = 0
  for _, op in ipairs(art_ops()) do
    local ok = op.op == kind
    for key, value in pairs(same or {}) do ok = ok and op[key] == value end
    if ok then n = n + 1 end
  end
  return n
end

function pending_tag() return timers[1] and timers[1].tag end

function run_spin()
  local S, n = require("slots.spin"), 0
  while S.is_spinning() do
    tick()
    n = n + 1
  end
  return n
end

reset()
