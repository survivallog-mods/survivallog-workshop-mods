local R = {}

local C = require("slots.cabinet")
local P = require("slots.paint")
local T = require("slots.table")
local S = require("slots.spin")

local F = { TICK = 33, ACC = 180, DEC = 520, BOUNCE = 240, SPEED = 13, OVER = 0.22 }

R.TICK_MS, R.HOLD_MS, R.TAG, R.HOLD_TAG = F.TICK, 2560, "spin", "hold"
R.STOPS, R.TEASE = { 1100, 1500, 1900 }, 900

local frame, total, tease = 0, 0, false
local plans, strips, final, result, shown = nil, {}, nil, nil, { 5, 5, 5 }

local function round(value)
  return math.floor(value * 100 + 0.5) / 100
end

function R.travel(p, t)
  if t >= p.stop then return p.length end
  local a, b, c, v = F.ACC, p.cruise, F.DEC, p.speed
  if t >= a + b + c then return p.length + F.OVER * math.sin(math.pi * (t - a - b - c) / F.BOUNCE) end
  if t < a then return v * t * t / (2000 * a) end
  local moved = v * a / 2000
  if t < a + b then return moved + v * (t - a) / 1000 end
  local u = (t - a - b) / c
  return moved + v * b / 1000 + v * c / 1000 * (u - u * u + u * u * u / 3)
end

local function plan(stop)
  local cruise = stop - F.ACC - F.DEC - F.BOUNCE
  local span = F.ACC / 2000 + cruise / 1000 + F.DEC / 3000
  local length = math.max(3, math.floor(F.SPEED * span + 0.5))
  return { stop = stop, cruise = cruise, length = length, speed = length / span }
end

local function stripmake(start, target, length)
  local strip, prev = {}, nil
  for j = -2, length + 2 do
    local s
    if j == 0 then
      s = start
    elseif j == length then
      s = target
    else
      s = math.random(1, 6)
      if s == prev then s = prev % 6 + 1 end
      if (j == length - 1 or j == length + 1) and s == target then s = target % 6 + 1 end
    end
    strip[j + 3], prev = s, s
  end
  return strip
end

local function ease(u)
  return 1 - (1 - u) ^ 3
end

local function lever(t)
  local rest, down = C.LEVER.idle, C.LEVER.down
  if t < 140 then return rest + (down - rest) * ease(t / 140) end
  if t < 300 then return down end
  if t < 640 then
    local back = (t - 300) / 340 - 1
    return down + (rest - down) * (1 + 2.70158 * back ^ 3 + 1.70158 * back ^ 2)
  end
  return rest
end

local function spin_bulbs(ops, t)
  local step, halo = math.floor(t / 100), 0.45
  local function lit(i) return (i + step) % 2 == 0 end
  if tease and t >= R.STOPS[2] then
    step, halo = math.floor(t / 170), 0.5
    function lit() return step % 2 == 0 end
    P.band(ops, round(0.13 + 0.1 * math.sin(t * 2 * math.pi / 560)))
  end
  P.bulbs(ops, lit, halo)
end

local function spin_ops(t)
  local ops, moved, landed = {}, {}, {}
  for i = 1, 3 do
    moved[i] = R.travel(plans[i], t)
    landed[i] = t >= plans[i].stop and t < plans[i].stop + 220
  end
  P.symbols(ops, strips, moved)
  P.frame(ops, landed)
  spin_bulbs(ops, t)
  P.lever(ops, lever(t))
  return ops
end

local function comma(n)
  local out = tostring(n)
  while true do
    local next = out:gsub("^(-?%d+)(%d%d%d)", "%1,%2")
    if next == out then return next end
    out = next
  end
end

local function rest_ops(winning, title)
  local ops = {}
  P.symbols(ops, strips, { 0, 0, 0 })
  P.frame(ops, nil, title)
  if time.phase() ~= "pre" then
    P.bulbs(ops, function() return false end)
  elseif winning then
    P.band(ops, 0.26)
    P.bulbs(ops, function() return true end, 0.45)
  else
    P.bulbs(ops, function() return true end)
  end
  P.lever(ops, C.LEVER.idle)
  return ops
end

local function settle(win)
  for i = 1, 3 do
    local strip, around = strips[i], {}
    for k = -2, 2 do around[k + 3] = strip[plans[i].length + k + 3] end
    strips[i], shown[i] = around, final[i]
  end
  local msg, prize, pop = 0, nil, nil
  if result.kind == "lose" then
    hint.show("slots_lose")
  elseif result.kind == "pair" then
    if S.prize() > 0 then
      msg, prize, pop = 7, T.PAIR_PAY, "r_unpaid"
    else
      hint.show("slots_pair", T.PAIR_PAY)
    end
  else
    msg, prize, pop = 3, result.pay, "r_triple"
    if final[1] == 1 and final[2] == 1 and final[3] == 1 then msg, pop = 4, "r_jackpot" end
  end
  local held = prize ~= nil and S.prize() > 0
  ui.set(win, "msg", msg)
  if prize then ui.set(win, "prize", prize) end
  S.finish()
  ui.set(win, "cash", player.money())
  S.sync(win)
  ui.set(win, "art", rest_ops(result.kind ~= "lose", held and "$" .. comma(prize) or nil))
  if result.kind == "pair" and not held then ui.after(win, R.HOLD_MS, R.HOLD_TAG) end
  if result.kind == "pair" then
    ui.fx(win, "flash", { color = "gold" })
    sound.play("official:confirm")
  elseif result.kind == "triple" then
    if msg == 4 then
      ui.fx(win, "coins", { level = "l" })
      ui.fx(win, "confetti", { level = "l" })
      ui.play(win, "rays", { color = "gold" })
    else
      ui.fx(win, "coins", { level = "m" })
    end
    sound.play("official:reward")
  else
    sound.play("official:cancel")
  end
  if pop then ui.fx(win, "pop", { node = pop }) end
end

function R.on_claim(win)
  ui.set(win, "art", rest_ops(false))
  ui.fx(win, "pop", { node = "r_paid" })
end

function R.start(win, outcome)
  result, final = outcome, T.reels(outcome)
  tease = final[1] == final[2]
  plans = {}
  for i = 1, 3 do
    plans[i] = plan(R.STOPS[i] + (i == 3 and tease and R.TEASE or 0))
    strips[i] = stripmake(shown[i], final[i], plans[i].length)
  end
  frame = 0
  total = plans[3].stop
  ui.set(win, "art", spin_ops(0))
  ui.set(win, "ready", false)
  ui.set(win, "msg", outcome.free and 6 or 0)
  sound.play(outcome.free and "official:click" or "official:coin")
  ui.after(win, R.TICK_MS, R.TAG)
end

function R.on_timer(e)
  local win = e.win
  if e.node == R.TAG then
    frame = frame + 1
    local t = frame * R.TICK_MS
    if t >= total then return settle(win) end
    ui.set(win, "art", spin_ops(t))
    ui.after(win, R.TICK_MS, R.TAG)
  elseif e.node == R.HOLD_TAG and not S.is_spinning() then
    ui.set(win, "art", rest_ops(false))
  end
end

function R.on_open(win)
  R.reset()
  shown = { 5, 5, 5 }
  for i = 1, 3 do
    strips[i] = {}
    for k = -2, 2 do strips[i][k + 3] = 5 end
  end
  ui.set(win, "art", rest_ops(false))
end

function R.reset()
  frame = 0
end

R._reset = R.reset

return R
