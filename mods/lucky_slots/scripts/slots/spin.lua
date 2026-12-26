local S = {}

local T = require("slots.table")

local FREE, PRIZE, SYMBOL = "slots_free", "slots_prize", "slots_sym"

local spinning, concealed = false, 0

function S.is_free()
  return store.get(FREE) ~= 0
end

function S.prize()
  return store.get(PRIZE) or 0
end

function S.symbol()
  return store.get(SYMBOL) or 0
end

function S.is_spinning()
  return spinning
end

function S.finish()
  spinning, concealed = false, 0
end

function S.concealed()
  return concealed
end

function S.sync(win)
  local held = S.prize()
  ui.set(win, "free", S.is_free() and held <= 0)
  ui.set(win, "pending", held)
  ui.set(win, "ready", time.phase() == "pre" and not spinning and held <= 0)
end

S.reset, S._reset = S.finish, S.finish

function S.go()
  if time.phase() ~= "pre" then return nil, "closed" end
  if spinning then return nil, "busy" end
  if S.prize() > 0 then return nil, "pending" end
  local free = S.is_free()
  if not free and player.money() < T.COST then return nil, "poor" end
  if free then
    store.set(FREE, 0)
  else
    local ok, why = money.pay(T.COST)
    if not ok then
      if why == "not_enough" then return nil, "poor" end
      return nil, "blocked"
    end
  end
  local outcome = T.roll(math.random(0, 9999))
  outcome.free = free
  if outcome.kind == "pair" then
    if money.give(outcome.pay) then concealed = outcome.pay else outcome.held = true end
  end
  if outcome.kind == "triple" or outcome.held then
    store.set(PRIZE, outcome.pay)
    store.set(SYMBOL, outcome.kind == "triple" and outcome.sym or 0)
  end
  spinning = true
  return outcome
end

function S.claim()
  local amount, symbol = S.prize(), S.symbol()
  if amount <= 0 then return nil, nil, "none" end
  if not money.give(amount) then return nil, nil, "blocked" end
  store.set(PRIZE, 0)
  store.set(SYMBOL, 0)
  return amount, symbol
end

return S
