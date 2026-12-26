local F = require("heiress.finale")
local CARD = "card:evening_dress"
local GLASS, SCARRED, GROWN = "buff:heiress_glass_heart", "buff:heiress_scarred_heart", "buff:heiress_grown_heart"

local function settle(tough, esc, buffs, card)
  reset()
  if card ~= false then stub.protagonist = CARD end
  stub.buffs = buffs
  counter.set("tough", tough)
  counter.set("escape", esc or 0)
  event.on("story_done", function() F.on_result({ event = "heiress_finale_keep" }) end)
  fire("story_done", {})
end

settle(5, 0, { [GLASS] = true })
eq(stub.buffs[GLASS], nil, "玻璃心去掉"); eq(stub.buffs[GROWN], true, "坚韧够且逃避少：长出来的心")
eq(#called("buff.add") + #called("buff.remove"), 3, "加删合计正好 3 次")
eq(tag.has("heiress_finale_done"), true); eq(tag.has("save:heiress_finale"), true, "跨轮回标签")
eq(stub.hints[1][1], "heiress_hint_grown")

settle(5, 1, { [GLASS] = true })
eq(stub.buffs[GROWN], true, "坚韧 5 逃避 1（净值 4）：仍拿长出来的心")

settle(5, 2, { [GLASS] = true })
eq(stub.buffs[SCARRED], true, "坚韧 5 逃避 2（净值 3 < 4）：落入结痂的心")
eq(stub.hints[1][1], "heiress_hint_scarred", "逃避不足 3 时走普通结痂提示")

settle(6, 3, { [GLASS] = true })
eq(stub.buffs[SCARRED], true, "逃避 3（净值 3 < 4）：即使坚韧 6 也落入结痂的心")
eq(stub.hints[1][1], "heiress_hint_scarred_escape", "高逃避时走沉重结痂提示")

settle(4, 0, { [GLASS] = true })
eq(stub.buffs[SCARRED], true, "坚韧不够，结痂的心"); eq(stub.hints[1][1], "heiress_hint_scarred")

settle(5, 0, { [SCARRED] = true })
eq(stub.buffs[SCARRED], nil, "带记忆的一轮：旧的结痂的心也去掉"); eq(stub.buffs[GROWN], true)

settle(4, 0, { [SCARRED] = true })
eq(stub.buffs[SCARRED], true, "带记忆、坚韧不够：结痂的心原样留着"); eq(stub.buffs[GROWN], nil)
eq(#called("buff.add") + #called("buff.remove"), 1, "不先删再挂同一条")

settle(5, 0, { [GLASS] = true }, false)
eq(#called("buff.add"), 0, "不是这张卡：不换心"); eq(tag.has("heiress_finale_done"), false)
