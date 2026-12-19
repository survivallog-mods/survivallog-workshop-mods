local T = {}

T.MULT = { [1] = 0.5, [2] = 1, [3] = 1.5, [4] = 2 }
T.TIER_START = { 1, 3, 6, 11, 21 }
T.COMMON = { 20001, 20005, 20004, 20003 }
T.MID = { 20300, 20301, 20310, 20210 }

local CAP_GAIN = { 0, 0, 1, 2, 3 }
local CAP_LOSS = { 1, 1, 2, 2, 3 }
local POTION = { { 5, 5 }, { 10, 10 }, { 10, 10, 10 }, { 15, 15, 15, 5 }, { 15, 15, 15, 10 } }
local POTION_DIMS = { "morale", "stamina", "satiety", "vitality" }
local HIT = { { -10 }, { -20, -10 }, { -20, -20, -10 }, { -30, -20, -20 }, { -30, -30, -20 } }
local HIT_DIMS = { "morale", "stamina", "satiety" }
local MATERIALS = { { 0, 0 }, { 2, 0 }, { 2, 1 }, { 3, 2 }, { 4, 3 } }
local MILESTONE = { nil, "ration", nil, "tea", "medal" }

function T.half_up(x)
  if x >= 0 then return math.floor(x + 0.5) end
  return -math.floor(-x + 0.5)
end

function T.tier_of(streak)
  for tier = 5, 2, -1 do
    if streak >= T.TIER_START[tier] then return tier end
  end
  return 1
end

function T.break_tier_of(streak)
  if streak < 1 then return 1 end
  return streak > 5 and 5 or streak
end

function T.cap_gain(tier)
  return CAP_GAIN[tier]
end

function T.cap_loss(tier, diff)
  local n = T.half_up(CAP_LOSS[tier] * T.MULT[diff])
  return n < 1 and 1 or n
end

function T.potion(tier, diff)
  local out = {}
  for i, base in ipairs(POTION[tier]) do
    local n = T.half_up(base * T.MULT[diff])
    if n > 0 then out[POTION_DIMS[i]] = n end
  end
  return out
end

function T.tonic_key(tier, diff)
  return "item:pact_tonic_t" .. tier .. "_d" .. diff
end

function T.attr_hit(tier, diff)
  local out = {}
  for i, base in ipairs(HIT[tier]) do
    local n = T.half_up(base * T.MULT[diff])
    out[HIT_DIMS[i]] = n < -50 and -50 or n
  end
  return out
end

function T.materials(tier, diff)
  local base = MATERIALS[tier]
  return { common = T.half_up(base[1] * T.MULT[diff]), mid = T.half_up(base[2] * T.MULT[diff]) }
end

function T.again_hit(diff)
  return T.half_up(3 * T.MULT[diff])
end

function T.void_cap(diff)
  return 2 * T.half_up(-5 * T.MULT[diff])
end

function T.milestone(tier)
  return MILESTONE[tier]
end

function T.ward_key(tier)
  return "buff:pact_ward_" .. tier
end

function T.backlash_key(tier)
  return "buff:pact_backlash_" .. tier
end

return T
