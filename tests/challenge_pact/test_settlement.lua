local T = require("pact.tables")
local L = require("pact.ledger")
local St = require("pact.state")
local S = require("pact.settlement")
local DEFENSE = require("pact.contracts").DEFENSE

local function hit(btier, diff)
  return T.attr_hit(btier, diff)
end

reset(); stub.day = 2; stub.hour = 1
activate("vegetarian")
S.begin_event(); S.on_day_start(1)
eq(L.marker(), 1, "灾变那一天只写标记")
S.begin_event(); S.on_day_start(2)
eq(#called("inv.add"), 1, "一档只有补剂")
eq(called("inv.add")[1][1], "item:pact_tonic_t1_d2")
deep(called("inv.add")[1][3], { drop = true }, "放不下就放脚边")
eq(L.streaks().keep, 1); eq(St.get().cap.up, 0, "一档不涨上限")
eq(L.marker(), 2)
eq(profile.get("best_vegetarian"), 1, "个人纪录")

reset(); stub.day = 2; stub.hour = 1
stub.bag_space = 0
stub.random = { 1, 2, 1, 2, 1, 2, 1, 3, 4 }
activate("vegetarian")
S.begin_event(); S.on_day_start(1)
for d = 2, 6 do
  stub.day = d
  S.begin_event(); S.on_day_start(d)
end
eq(#called("inv.add"), 11, "前两天只有补剂，第 3 到 5 天各是补剂加两件常见材料")
eq(T.tier_of(L.streaks().keep), 2, "第 5 天是二档")
eq(St.get().unlocked.ration, true, "第一次进二档解锁干粮")
eq(#called("recipe.unlock"), 1)
stub.day = 7
S.begin_event(); S.on_day_start(7)
eq(#called("inv.add"), 15, "补剂加两件常见、一件中级")
local last = called("inv.add")
eq(last[12][1], "item:pact_tonic_t3_d2"); eq(last[13][1], 20001)
eq(last[14][1], 20004); eq(last[15][1], 20210)
eq(L.streaks().keep, 6); eq(St.get().cap.up, 1, "三档每天 +1")
eq(St.get().unlocked.tea, nil)
eq(#stub.bag, 0, "背包是满的，一件都塞不进去")
local tonics = 0
for _, ref in ipairs(stub.ground) do
  if ref:sub(1, 15) == "item:pact_tonic" then tonics = tonics + 1 end
end
eq(tonics, 6, "背包是满的，补剂掉在脚边，没有白丢")
S.begin_event(); S.reconcile(7, 1)
eq(buff.has(actor.player(), "buff:pact_ward_3"), true, "三档庇佑")
eq(buff.has(actor.player(), "buff:pact_cap_up_01"), true, "上限特质挂上了")

reset(); stub.day = 10; stub.hour = 13
stub.attrs = { satiety = 80, morale = 35, stamina = 25, vitality = 80 }
activate("nocraft")
L.mark(9, "break", 9)
S.begin_event(); S.on_violation("nocraft", 10, 13, "brk_craft")
eq(stub.attrs.morale, 30, "心态 35 想扣 30，只扣到 30")
eq(stub.attrs.stamina, 25, "精力不到 30 不扣")
eq(stub.attrs.vitality, 80, "不扣生命")
eq(stub.attrs.satiety, 80, "二档只扣心态和精力")
eq(#called("attr.add"), 2, "只动了心态，分两次扣到 30")
eq(buff.has(actor.player(), "buff:pact_backlash_2"), true)
eq(#called("buff.add"), 1)
eq(St.get().cap.down, 2, "不做东西是重度，二档扣 2")
deep(L.streaks(), { keep = 0, brk = 2 })
eq(stub.hints[1][1], "brk_craft"); eq(stub.hints[1][2], 2, "飘字里是连续天数")
S.begin_event(); S.on_violation("nocraft", 10, 20, "brk_craft")
eq(stub.attrs.morale, 30, "再犯只扣 3，但已经到 30，不再调")
eq(#called("attr.add"), 2); eq(#called("buff.add"), 1, "再犯不再挂反噬")

reset(); stub.day = 10; stub.hour = 13
activate("nosnack")
S.begin_event(); S.on_violation("nosnack", 10, 13, "brk_eat")
eq(stub.attrs.morale, 80 + hit(1, 1).morale, "轻度一档：心态扣 5")
S.begin_event(); S.on_violation("nosnack", 10, 14, "brk_eat")
eq(stub.attrs.morale, 80 + hit(1, 1).morale - T.again_hit(1), "再犯再扣 2，不是加回去")
eq(stub.hints[#stub.hints][1], "brk_again"); eq(stub.hints[#stub.hints][2], T.again_hit(1))

reset(); stub.day = 10; stub.hour = 13
activate("vegetarian")
L.mark(9, "break", 9)
stub.attrs.morale, stub.attrs.stamina = 60, 38
stub.attr_rate = { morale = 2.5, stamina = 2.5 }
S.begin_event(); S.on_violation("vegetarian", 10, 13, "brk_eat")
eq(stub.attrs.morale, 40, "掉倍率 2.5 倍：心态照样只扣 20")
eq(stub.attrs.stamina >= 30 and stub.attrs.stamina <= 31, true, "精力扣到 30 附近，不扣穿")
eq(#called("attr.add") <= 5, true, "不超过 5 次")
for _, c in ipairs(called("attr.add")) do eq(c[3] == math.floor(c[3]), true, "只传整数") end
stub.attrs.morale, stub.attrs.stamina = 80, 80
S.begin_event(); S.on_violation("vegetarian", 11, 13, "brk_eat")
eq(stub.attrs.morale, 60, "第二天进三档，按量到的倍率一次扣够 20"); eq(stub.attrs.stamina, 60)
eq(stub.attrs.satiety, 70, "没量过的那一项分两次扣")
eq(#called("attr.add"), 8, "量过的各一次，没量过的两次")
reset()
activate("vegetarian")
L.mark(9, "break", 9)
stub.attrs.stamina = 34
stub.attr_rate = { stamina = 3 }
S.begin_event(); S.on_violation("vegetarian", 10, 13, "brk_eat")
eq(stub.attrs.stamina >= 30, true, "只剩 4 点余地、倍率 3 倍，也不扣穿")

reset(); stub.day = 10; stub.hour = 13
activate("vegetarian")
S.begin_event(); S.on_violation("vegetarian", 10, 13, "brk_eat", 2110)
eq(stub.hints[1][1], "brk_eat", "取不到物品名字时照样飘字")
eq(#stub.hints[1], 2, "只是不带名字")
stub.names[2110] = "烤肉"
stub.day = 11
S.begin_event(); S.on_violation("vegetarian", 11, 13, "brk_eat", 2110)
eq(stub.hints[2][2], "烤肉", "取到名字就带上"); eq(stub.hints[2][3], 2)

reset(); stub.day = 4; stub.hour = 0
activate("goout")
S.begin_event(); S.on_day_start(1)
S.begin_event(); S.on_met("goout", 1, 10); S.on_day_start(2)
S.begin_event(); S.on_met("goout", 2, 11); S.on_day_start(3)
eq(L.streaks().keep, 2)
S.begin_event(); S.on_day_start(4)
eq(L.get(3).v, "break", "第 3 天没出门")
eq(buff.has(actor.player(), "buff:pact_backlash_1"), true)
eq(stub.attrs.morale, 70)

reset(); stub.day = 1; stub.hour = 10; stub.phase = "post"
St.sign("goout")
S.begin_event(); S.on_met("goout", 1, 10)
eq(L.met(1), 10, "立约以后、生效以前出的门也算")

reset(); stub.day = 20; stub.hour = 5
activate("vegetarian")
St.apply_cap("g10", "gain", 30)
S.begin_event(); S.reconcile(20, 5)
eq(buff.has(actor.player(), "buff:pact_cap_up_33"), true, "正向上限特质在身上")
reset_writes()
S.begin_event(); S.void_now(20)
eq(St.get().st, "voided"); eq(St.get().cap.up, 0); eq(St.get().cap.down, 10, "中度落到 −10")
eq(buff.has(actor.player(), "buff:pact_brand_1"), true)
for h = 6, 9 do
  S.begin_event(); S.reconcile(20, h)
end
eq(buff.has(actor.player(), "buff:pact_cap_up_33"), false, "毁约后正向上限撤掉")
eq(buff.has(actor.player(), "buff:pact_cap_up_34"), false)
eq(buff.has(actor.player(), "buff:pact_cap_down_4"), true, "负向上限挂上")
eq(buff.has(actor.player(), "buff:pact_cap_down_2"), true)

reset(); stub.day = 20; stub.hour = 5
stub.buffs = { ["buff:pact_cap_up_01"] = true }
S.begin_event(); S.reconcile(20, 5)
eq(buff.has(actor.player(), "buff:pact_cap_up_01"), false, "这一轮没有契约，身上残留的上限特质撤掉")

reset(); stub.day = 2; stub.hour = 0
activate("vegetarian")
S.begin_event(); S.on_day_start(1)
S.begin_event(); S.on_day_start(2)
eq(#stub.hints, 0, "0 点不发")
S.begin_event(); S.flush_hints(1)
eq(stub.hints[1][1], "keep_day"); eq(stub.hints[1][2], 1); eq(stub.hints[1][3], 1, "第 1 天，一档")

reset(); stub.day = 2; stub.hour = 1
activate("nomidnight")
S.begin_event(); S.on_day_start(1)
for d = 2, 3 do
  stub.day = d
  S.begin_event(); S.on_day_start(d)
end
stub.day = 4; stub.hour = 0
S.begin_event(); S.on_day_start(4)
S.begin_event(); S.reconcile(4, 0)
eq(#stub.hints, 0, "0 点攒着不发")
S.begin_event(); S.reconcile(4, 1)
eq(#stub.hints, 3, "解锁、进档、守约、破戒一起到，一次最多发 3 条")
S.begin_event(); S.reconcile(4, 2)
eq(#stub.hints, 6, "剩下的下个整点接着发")
eq(stub.hints[6][1], "brk_awake", "最后发的是 0 点那次熬夜")

reset(); stub.day = 3; stub.hour = 9
activate("nodefense")
local id = DEFENSE[1]
S.begin_event(); S.poll_defense(3)
stub.handles[id] = { 5, 6 }
S.begin_event(); S.poll_defense(3)
eq(L.get(3).v, "break", "多出来两件防御装置")

reset(); stub.day = 3; stub.hour = 9
activate("nodefense")
S.begin_event(); S.poll_defense(3)
for i = 1, 2 do stub.handles[DEFENSE[i]] = { 5, 6 } end
reset_writes()
S.begin_event(); S.poll_defense(3)
eq(#stub.hints, 1, "两种防御装置各多一件，只报一次")
eq(stub.hints[1][1], "brk_build"); eq(stub.hints[1][2], 1, "连续破戒第 1 天")
eq(#called("attr.add") <= 2, true, "属性只扣这一次")
