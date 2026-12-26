local Init = require("heiress.init")
local CARD = "card:evening_dress"

local function boot(turn, reason, memory)
  reset(); stub.protagonist = CARD
  if memory then tag.add("save:heiress_finale") end
  event.on("game_start", function() Init.on_game_start() end)
  event.on("hour_start", function() Init.on_hour_start() end)
  fire("game_start", { turn = turn, reason = reason })
end

reset()
event.on("game_start", function() Init.on_game_start() end)
fire("game_start", { turn = 0, reason = "new" })
eq(#called("buff.add"), 0, "不是这张卡：不挂特质"); eq(#called("inv.add"), 0, "不发东西")
eq(#called("sms.send"), 0, "不发短信"); eq(tag.has("heiress"), false, "不打标签")

boot(0, "new")
eq(tag.has("heiress"), true); eq(tag.has("heiress_init"), true)
local b = called("buff.add")
deep({ b[1][2], b[2][2], b[3][2] }, { "buff:heiress_fine_food", "buff:heiress_horsemanship", "buff:heiress_glass_heart" }, "三条特质")
eq(#called("inv.add"), 0, "开局不静默发任何物品")
eq(#called("money.give"), 0, "开局不静默发钱")
eq(#called("attr.add"), 1, "只调心态"); eq(stub.attrs.morale, 50, "心态 80 调到 50")
deep({ called("contact.meet")[1][1], called("contact.meet")[2][1] }, { "contact:heiress_mom", "contact:heiress_steward" }, "结识两位")
deep({ called("sms.send")[1][1], called("sms.send")[2][1] }, { "sms:heiress_sms_steward_intro", "sms:heiress_sms_mom_intro" }, "两条开场短信")
eq(#stub.hints, 1); eq(stub.hints[1][1], "heiress_hint_bag_sms")

reset_writes()
fire("game_start", { turn = 0, reason = "new" })
eq(#called("inv.add"), 0, "已有 heiress_init 时不重复发"); eq(#called("buff.add"), 0)

boot(1, "rebirth", true)
eq(called("buff.add")[3][2], "buff:heiress_scarred_heart", "带记忆的局挂结痂的心")
eq(stub.hints[2][1], "heiress_hint_memory", "多一句轮回记忆")

reset(); stub.protagonist = CARD; counter.set("heiress_fill_pass", 6)
event.on("game_start", function() Init.on_game_start() end)
fire("game_start", { turn = 1, reason = "rebirth" })
eq(counter.get("heiress_fill_pass"), 0, "新一轮从头校准")

boot(0, "new")
stub.caps = { satiety = 130, morale = 80, stamina = 130, vitality = 130 }
stub.attrs.satiety, stub.attrs.stamina, stub.attrs.vitality = 100, 100, 100
reset_writes()
fire("hour_start", { day = 0, hour = 1 })
eq(called("buff.add")[1][2], "buff:heiress_family_doctor", "第 1 步挂家庭医生")
eq(#called("inv.add"), 0, "第 1 步不静默发材料")
eq(#called("attr.add"), 0, "挂第四条的那一步不校准"); eq(tag.has("heiress_t4"), true)
stub.caps = { satiety = 145, morale = 80, stamina = 145, vitality = 145 }
reset_writes()
fire("hour_start", { day = 0, hour = 2 })
eq(#called("inv.add"), 0, "第 2 步不静默发材料")
eq(#called("attr.add"), 3, "心态已在 50，只补三项"); eq(stub.attrs.satiety, 145, "补到上限")
eq(tag.has("heiress_filled"), true, "一步到位就标记完成")
reset_writes()
fire("hour_start", { day = 0, hour = 3 })
eq(#called("attr.add"), 0, "完成后不再动"); eq(#called("inv.add"), 0)

boot(0, "new")
stub.caps = { satiety = 145, morale = 80, stamina = 145, vitality = 145 }
stub.attr_rate.satiety = 0
fire("hour_start", { day = 0, hour = 1 })
reset_writes()
for hour = 2, 6 do fire("hour_start", { day = 0, hour = hour }) end
eq(tag.has("heiress_filled"), false, "校准 5 次没到位先不封顶")
fire("hour_start", { day = 0, hour = 7 })
eq(tag.has("heiress_filled"), true, "做满 6 次封顶"); eq(counter.get("heiress_fill_pass"), 6)

reset(); stub.protagonist = CARD
event.on("hour_start", function() Init.on_hour_start() end)
fire("hour_start", { day = 20, hour = 9 })
eq(#called("inv.add"), 0, "旧档：没有开局就什么都不发"); eq(#called("buff.add"), 0)

reset()
event.on("hour_start", function() Init.on_hour_start() end)
fire("hour_start", { day = 0, hour = 1 })
eq(#called("inv.add"), 0, "不是这张卡：整点什么都不做")
