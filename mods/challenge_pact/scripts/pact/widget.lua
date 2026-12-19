local W = {}

local C = require("pact.contracts")
local T = require("pact.tables")
local L = require("pact.ledger")
local St = require("pact.state")

local WIN = "pact_widget"
local PATHS = { "ck", "keep", "tier", "today", "bbreak", "prog", "prog_max" }

function W.values()
  local out = { ck = 0, keep = 0, tier = 0, today = 0, bbreak = 0, prog = 0, prog_max = 1 }
  if not St.is_active() then return out end
  local streaks = L.streaks()
  local tier = T.tier_of(streaks.keep)
  local record = L.get(time.day())
  out.ck = C.index(St.get().contract)
  out.keep, out.tier, out.bbreak = streaks.keep, tier, streaks.brk
  out.today = record and record.v == "break" and 2 or 1
  if tier == 5 then
    out.prog, out.prog_max = 1, 1
  else
    out.prog = streaks.keep - T.TIER_START[tier] + 1
    out.prog_max = T.TIER_START[tier + 1] - T.TIER_START[tier]
  end
  return out
end

function W.refresh()
  local values = W.values()
  for _, name in ipairs(PATHS) do
    ui.set(WIN, name, values[name])
  end
end

function W.open()
  local values, data = W.values(), {}
  for _, name in ipairs(PATHS) do data[name] = values[name] end
  return ui.open(WIN, data)
end

return W
