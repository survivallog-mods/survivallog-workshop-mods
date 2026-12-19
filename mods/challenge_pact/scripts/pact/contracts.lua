local C = {}

C.MEAT = { [2] = true, [4] = true }
C.DRINK_STATION = { [50004] = true, [50005] = true }
C.HOME_STORAGE = {
  15000, 431, 90316, 15001, 15002, 80062, 321, 383, 80022, 80042, 80047, 80077, 80086, 80097,
  80130, 80132, 80156, 90354, 435, 449, 80068, 80081, 80083, 80084, 380, 409, 80157, 90349,
  90351, 90356, 90423, 80128, 90393, 90439, 326, 10000, 80126, 90331, 90337, 90339, 90437,
  90438, 90441, 393, 394, 395, 403, 446, 447, 10001, 80140, 80141, 80159, 80160, 90309, 10002,
  80032, 80034, 80035, 80121, 80122, 80123, 204, 90341, 10004, 80071, 374, 9057, 10003, 90391,
  9168,
}

C.DEFENSE = {}
for id = 36002, 36030 do
  C.DEFENSE[#C.DEFENSE + 1] = id
end

local RULES = {
  { "vegetarian", "diet", 2, "instant" },
  { "boozer", "diet", 2, "eod" },
  { "teetotal", "diet", 1, "instant" },
  { "nosnack", "diet", 1, "instant" },
  { "carnivore", "diet", 3, "instant" },
  { "nocraft", "hand", 3, "instant" },
  { "nocook", "hand", 3, "instant" },
  { "nogarden", "hand", 2, "instant" },
  { "nodefense", "hand", 4, "instant" },
  { "goout", "trip", 2, "eod" },
  { "stayhome", "trip", 4, "instant" },
  { "earlybird", "trip", 1, "instant" },
  { "nomed", "discipline", 3, "instant" },
  { "nomidnight", "discipline", 2, "instant" },
  { "selfsufficient", "discipline", 3, "instant" },
}

C.ORDER, C.CATEGORY, C.DIFF, C.MODE = {}, {}, {}, {}
local INDEX = {}
for i, rule in ipairs(RULES) do
  local key = rule[1]
  C.ORDER[i] = key
  INDEX[key] = i
  C.CATEGORY[key] = rule[2]
  C.DIFF[key] = rule[3]
  C.MODE[key] = rule[4]
end

function C.index(key)
  return INDEX[key]
end

function C.key(index)
  return C.ORDER[index]
end

return C
