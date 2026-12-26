local M = {}

local S = require("slots.spin")
local R = require("slots.reels")

local function pull(win)
  local outcome, why = S.go()
  if not outcome then
    if why == "poor" then ui.set(win, "msg", 5) end
    return
  end
  ui.set(win, "cash", player.money() - S.concealed())
  S.sync(win)
  R.start(win, outcome)
end

local function claim(win)
  local amount, symbol, why = S.claim()
  if not amount then
    if why == "blocked" then ui.set(win, "msg", 7) end
    return
  end
  ui.set(win, "msg", 8)
  ui.set(win, "prize", amount)
  ui.set(win, "cash", player.money())
  R.on_claim(win)
  S.sync(win)
  if symbol > 0 then
    local data = { prize = amount }
    if symbol ~= 1 then data.sym = symbol end
    ui.open(symbol == 1 and "slot_jackpot" or "slot_result", data)
  else
    sound.play("official:reward")
  end
end

function M.on_ui(e)
  local win = e.win
  if e.open then
    S.reset()
    R.on_open(win)
    local held, jackpot = S.prize(), S.symbol() == 1
    ui.set(win, "msg", held > 0 and (jackpot and 4 or 3) or 0)
    ui.set(win, "prize", held)
    ui.set(win, "cash", player.money())
    S.sync(win)
  elseif e.timer then
    R.on_timer(e)
  elseif e.node == "spin" or e.node == "spin_free" then
    pull(win)
  elseif e.node == "claim" then
    claim(win)
  end
end

function M._reset()
  S.reset()
  R.reset()
end

return M
