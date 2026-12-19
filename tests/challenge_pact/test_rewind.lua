local L = require("pact.ledger")
local St = require("pact.state")
local S = require("pact.settlement")

local function keep_days(n)
  stub.day = 2; stub.hour = 1
  activate("vegetarian")
  S.begin_event(); S.on_day_start(1)
  for d = 2, n + 1 do
    stub.day = d
    S.begin_event(); S.on_day_start(d)
  end
end

reset(); keep_days(5)
eq(#called("inv.add"), 11, "前两天各一瓶，后三天各一瓶加两件材料")
reset_writes()
stub.day = 6; stub.hour = 0
counter.set("pact_settled_day", 5)
S.begin_event(); S.reconcile(6, 0)
eq(#called("inv.add"), 3, "补发第 5 天的补剂和材料")
eq(L.marker(), 6)
S.begin_event(); S.reconcile(6, 1)
eq(#called("inv.add"), 3, "不重复补发")
local n = 0
for _, e in ipairs(St.get().log) do
  if e.kind == "keep" and e.d == 5 then n = n + 1 end
end
eq(n, 1, "日志不重复记")

reset(); stub.day = 9; stub.hour = 0
activate("nomidnight")
S.begin_event(); S.on_day_start(1)
L.mark_break(9, 13, 20)
L.truncate(9, 0, 0)
stub.sleeping = false
S.begin_event(); S.reconcile(9, 0)
eq(L.get(9).h, 0, "下午那条没了，换成 0 点这次")
eq(stub.attrs.morale, 70, "只罚了一次")

reset(); stub.day = 9; stub.hour = 0
activate("nomidnight")
S.begin_event(); S.on_day_start(1)
L.mark_break(9, 0)
S.begin_event(); S.reconcile(9, 0)
eq(stub.attrs.morale, 80, "0 点已经罚过就不再罚")

reset(); stub.day = 9; stub.hour = 0
activate("nomidnight")
stub.sleeping = true
S.begin_event(); S.reconcile(9, 0)
eq(L.get(9), nil, "0 点在睡，没破戒")
stub.sleeping = false
S.begin_event(); S.reconcile(9, 0)
eq(L.get(9), nil, "0 点查过了，醒了再读档也不重查")
eq(stub.attrs.morale, 80)

reset(); keep_days(8)
local before = #called("inv.add")
stub.day = 9; stub.hour = 7
S.begin_event(); S.reconcile(9, 7)
eq(#called("inv.add"), before, "平常读档不补发")

reset(); stub.day = 3; stub.hour = 1
activate("vegetarian")
S.begin_event(); S.on_day_start(1)
S.begin_event(); S.on_day_start(2)
S.begin_event(); S.on_day_start(3)
stub.day = 10; stub.hour = 0
S.begin_event(); S.on_day_start(10)
for d = 3, 9 do eq(L.get(d).v, "pass", "第 " .. d .. " 天顺延") end
eq(L.streaks().keep, 2, "跳过的日子不增不减")
eq(#called("inv.add"), 2, "跳过的日子不发补剂")

reset(); stub.day = 3; stub.hour = 1
activate("vegetarian")
S.begin_event(); S.on_day_start(1)
S.begin_event(); S.on_day_start(2)
S.begin_event(); S.on_day_start(3)
stub.day = 4; stub.hour = 2
S.begin_event(); S.reconcile(4, 2)
eq(L.marker(), 4, "补做了第 3 天的结算")
eq(L.get(3).v, "keep")
eq(#called("inv.add"), 5, "第 1、2 天各一瓶，第 3 天进二档：一瓶加两件材料")

reset(); stub.day = 3; stub.hour = 0
activate("goout")
S.begin_event(); S.on_day_start(1)
stub.day = 3
S.begin_event(); S.on_day_start(3)
eq(stub.attrs.morale, 70, "第 2 天没出门，罚了一次")
eq(St.get().cap.down, 1)
reset_writes()
stub.attrs.morale = 80
counter.set("pact_settled_day", 2)
S.begin_event(); S.reconcile(3, 0)
eq(stub.attrs.morale, 70, "属性补罚一次")
eq(St.get().cap.down, 1, "上限不重复扣")

reset(); keep_days(6)
eq(St.get().cap.up, 1, "守约第 6 天进三档：上限 +1")
stub.day = 7; stub.hour = 0; stub.phase = "post"
counter.set("pact_settled_day", 6)
reload_main()
fire("hour_start", { day = 7, hour = 1 })
eq(St.get().cap.up, 1, "翻回当天 0 点再补结算：上限不多加一次")

reset(); stub.day = 9; stub.hour = 13
activate("nocraft")
stub.phase = "post"
S.begin_event(); S.on_violation("nocraft", 9, 13, "brk_craft")
eq(St.get().cap.down, 2, "破戒扣了上限")
stub.hour = 0
counter.set("pact_settled_day", 9)
reload_main()
fire("hour_start", { day = 9, hour = 1 })
eq(L.get(9), nil, "翻回当天 0 点：下午那次破戒作废")
eq(St.get().cap.down, 0, "它扣的上限也跟着作废")
local breaks = 0
for _, e in ipairs(St.get().log) do
  if e.kind == "break" then breaks = breaks + 1 end
end
eq(breaks, 0, "日志里也没有了")

reset(); stub.day = 9; stub.hour = 0
activate("nosnack")
stub.phase = "post"; stub.min = 30
S.begin_event(); S.on_violation("nosnack", 9, 0, "brk_eat")
eq(L.get(9).v, "break")
stub.min = 0
reload_main()
fire("hour_start", { day = 9, hour = 1 })
eq(L.get(9), nil, "翻回当天 0 点：0 点半那次当场破戒作废")
eq(L.streaks().brk, 0, "连续破戒天数也不算")
eq(St.get().cap.down, 0, "它扣的上限也跟着作废")

reset(); stub.day = 9; stub.hour = 13
activate("nosnack")
stub.phase = "post"; stub.min = 10
S.begin_event(); S.on_violation("nosnack", 9, 13, "brk_eat")
stub.min = 5
reload_main()
fire("hour_start", { day = 9, hour = 14 })
eq(L.get(9), nil, "存档是 13:05 的、13:10 破的戒：读回 13:05 以后作废")

reset(); stub.day = 9; stub.hour = 13
activate("nosnack")
stub.phase = "post"; stub.min = 10
S.begin_event(); S.on_violation("nosnack", 9, 13, "brk_eat")
stub.min = 20
reload_main()
fire("hour_start", { day = 9, hour = 14 })
eq(L.get(9).v, "break", "13:10 破的戒、13:20 存的档：读回来还在")

reset()
activate("vegetarian")
stub.day, stub.hour, stub.min = 10, 5, 0; St.apply_cap("g10", "gain", 30)
stub.day, stub.hour, stub.min = 20, 10, 0
S.begin_event(); S.void_now(20)
eq(St.get().st, "voided"); eq(St.get().cap.down, 10, "中度毁约落到 −10")
St.rollback(20, 12, 0)
eq(St.get().st, "voided", "落在毁约之后读档：还是毁约")
stub.hour, stub.min = 0, 0
reload_main()
eq(St.get().st, "active", "翻回毁约之前：契约恢复")
deep(St.get().cap, { up = 30, down = 0 }, "上限回到毁约前")
local voids = 0
for _, e in ipairs(St.get().log) do
  if e.kind == "void" then voids = voids + 1 end
end
eq(voids, 0, "日志里的毁约也没了")
fire("hour_start", { day = 20, hour = 1 })
eq(buff.has(actor.player(), "buff:pact_cap_down_4"), false, "负向上限撤掉")
eq(buff.has(actor.player(), "buff:pact_cap_up_33"), true, "正向上限回来")
