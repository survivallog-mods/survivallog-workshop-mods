local T = {}

T.COST = 50
T.TOTAL = 10000
T.SYMBOLS = { 2915, 2539, 2551, 2125, 2127, 2533 }
T.TRIPLE_W = { 150, 350, 500, 900, 1500, 2700 }
T.TRIPLE_PAY = { 1000, 400, 300, 250, 150, 100 }
T.PAIR_W = 2000
T.PAIR_PAY = 50
T.PAIR_SYMBOL_W = { 0, 10, 20, 80, 150, 240 }

local function sum(weights)
  local acc = 0
  for _, w in ipairs(weights) do acc = acc + w end
  return acc
end

local TRIPLE_TOTAL = sum(T.TRIPLE_W)
local PAIR_SYMBOL_TOTAL = sum(T.PAIR_SYMBOL_W)

local function pick(r, weights)
  local acc = 0
  for i, w in ipairs(weights) do
    acc = acc + w
    if r < acc then return i end
  end
end

function T.roll(r)
  if r < TRIPLE_TOTAL then
    local sym = pick(r, T.TRIPLE_W)
    return { kind = "triple", sym = sym, pay = T.TRIPLE_PAY[sym] }
  end
  if r < TRIPLE_TOTAL + T.PAIR_W then return { kind = "pair", pay = T.PAIR_PAY } end
  return { kind = "lose", pay = 0 }
end

local function draw(pool)
  return table.remove(pool, math.random(1, #pool))
end

function T.reels(outcome)
  local pool = { 1, 2, 3, 4, 5, 6 }
  if outcome.kind == "triple" then
    local id = outcome.sym
    return { id, id, id }
  end
  if outcome.kind == "pair" then
    local s = pick(math.random(1, PAIR_SYMBOL_TOTAL) - 1, T.PAIR_SYMBOL_W)
    local pos = math.random(1, 3)
    table.remove(pool, s)
    local o = draw(pool)
    if pos == 1 then return { s, s, o } end
    if pos == 2 then return { s, o, s } end
    return { o, s, s }
  end
  return { draw(pool), draw(pool), draw(pool) }
end

return T
