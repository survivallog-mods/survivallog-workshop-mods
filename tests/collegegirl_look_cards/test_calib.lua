local C = require("heiress.calib")
local CARD = "card:evening_dress"

eq(C.delta("morale", 120, 120), -50, "目标是 50 不是上限，单次最多 -50")
eq(C.delta("morale", 30, 80), 20, "低于目标往上调")
eq(C.delta("morale", 50.4, 80), 0, "差不足 1 不动")
eq(C.delta("morale", 92.6, 100), -42, "负的小数向零取整")
eq(C.delta("satiety", 100.4, 145), 44, "正的小数向零取整")
eq(C.delta("satiety", 100, 160), 50, "其余补到上限，单次最多 +50")
eq(C.delta("vitality", 140, 100), -20, "生命单次最多 -20")

local caps = { satiety = 145, stamina = 145, vitality = 145 }
eq(C.done({ morale = 53, satiety = 143, stamina = 145, vitality = 145 }, caps), true, "心态 53、饱腹差 2 算到位")
eq(C.done({ morale = 54, satiety = 145, stamina = 145, vitality = 145 }, caps), false, "心态 54 没到位")
eq(C.done({ morale = 50, satiety = 142, stamina = 145, vitality = 145 }, caps), false, "饱腹差 3 没到位")

local passed
local function scenario(rate)
  reset(); stub.protagonist = CARD
  stub.caps = { satiety = 145, morale = 80, stamina = 145, vitality = 145 }
  stub.attrs = { satiety = 100, morale = 100, stamina = 100, vitality = 100 }
  stub.attr_rate.morale = rate
  passed = nil
  event.on("hour_start", function() passed = C.pass() end)
end

scenario(1)
fire("hour_start", {})
eq(passed, true, "倍率是 1：一步到位"); eq(#called("attr.add"), 4, "四项各调一次")
eq(stub.attrs.morale, 50, "心态到位"); eq(stub.attrs.satiety, 145, "饱腹补到上限")

scenario(1.2)
fire("hour_start", {})
eq(passed, false, "倍率把心态扣过头，没到位"); eq(stub.attrs.morale, 40, "-50 乘 1.2")
reset_writes()
fire("hour_start", {})
eq(passed, true, "第二次补到位"); eq(stub.attrs.morale, 52, "+10 乘 1.2"); eq(#called("attr.add"), 1, "第二次只调心态")
