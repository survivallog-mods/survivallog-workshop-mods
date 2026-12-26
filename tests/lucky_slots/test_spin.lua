local S = require("slots.spin")
local function n(name) return #called(name) end
local args, order = {}, {}
local real_random, real_pay, real_give = math.random, money.pay, money.give
math.random = function(m, v)
  args[#args + 1] = { m, v }; order[#order + 1] = "roll"; return real_random(m, v)
end
money.pay = function(k) order[#order + 1] = "pay"; return real_pay(k) end
money.give = function(k) order[#order + 1] = "give"; return real_give(k) end

reset(); eq(S.is_free(), true, "没有记录算免费"); store.set("slots_free", 0); eq(S.is_free(), false)
eq(S.prize(), 0, "没有待领的奖金")

reset(); stub.phase = "post"; stub.money = 500; stub.random = { ROLL.lose, 99 }
local o, why = act(S.go)
eq(o, nil, "灾后不摇"); eq(why, "closed"); eq(stub.money, 500); eq(#stub.random, 2, "不消耗随机数"); eq(#args, 0)

reset(); stub.money = 49; store.set("slots_free", 0); stub.random = { 99 }
o, why = act(S.go)
eq(o, nil, "钱不够不摇"); eq(why, "poor"); eq(stub.money, 49, "一分不扣"); eq(n("money.pay"), 0)
eq(#stub.random, 1, "钱不够时不抽结果"); eq(#args, 0)

reset(); stub.money = 50; store.set("slots_free", 0); stub.random = { ROLL.lose, 99 }
o, why = act(S.go)
eq(o.kind, "lose", "正好 50 能摇"); eq(stub.money, 0); eq(n("money.pay"), 1); eq(n("money.give"), 0)
eq(S.is_spinning(), true); eq(#stub.random, 1, "只抽一次"); deep(args, { { 0, 9999 } }, "抽取范围")
args = {}
o, why = act(S.go)
eq(o, nil, "滚动中不接单"); eq(why, "busy"); eq(n("money.pay"), 1, "不扣第二次"); eq(stub.money, 0); eq(#args, 0, "滚动中不抽结果")

reset(); stub.money = 200; stub.random = { ROLL.lose, 99 }
o = act(S.go)
eq(o.free, true, "没有记录时第一次免费"); eq(stub.money, 200, "免费不扣钱"); eq(n("money.pay"), 0)
eq(store.get("slots_free"), 0, "用掉后记下")
stub.random = { ROLL.lose, 99 }; S.finish()
o = act(S.go)
eq(o.free, false); eq(stub.money, 150, "第二次照常扣钱")

reset(); stub.money = 0; stub.random = { ROLL.pair }; order = {}
o = act(S.go)
eq(o.kind, "pair"); eq(n("money.give"), 1, "两个相同退回的钱，点下去那一下就退"); eq(stub.money, 50)
eq(S.prize(), 0, "退回的不算待领的奖金"); deep(order, { "roll", "give" }, "免费摇不扣钱")
eq(S.concealed(), 50, "免费摇的两个相同：这 50 也等停稳再显示，点下去时余额看着没变")

reset(); stub.money = 200; store.set("slots_free", 0); stub.random = { ROLL.pair }
o = act(S.go)
eq(o.kind, "pair"); eq(stub.money, 200, "收费摇的两个相同：扣 50 又退 50，净额不变")
eq(S.concealed(), 50, "退回的 50 先不显示，等滚轮停稳再亮出来")
S.finish(); eq(S.concealed(), 0, "演完就不再藏")

reset(); stub.money = 0; stub.random = { 0 }; order = {}
o = act(S.go)
eq(o.kind, "triple"); eq(o.pay, 1000); eq(n("money.give"), 0, "三个相同的奖金不在这时发"); eq(stub.money, 0)
eq(S.prize(), 1000, "奖金先记着"); deep(order, { "roll" }, "免费摇只抽结果")

reset(); stub.money = 100; store.set("slots_free", 0); stub.random = { 0, 99 }; order = {}
o = act(S.go)
eq(o.kind, "triple"); eq(o.sym, 1); eq(o.pay, 1000); eq(stub.money, 50, "只扣了成本"); eq(n("money.give"), 0)
eq(S.symbol(), 1, "记下中的是哪种图案")
eq(o.unpaid, nil); eq(#stub.random, 1, "只抽一次"); deep(order, { "pay", "roll" }, "收费摇的顺序：扣钱、抽结果")
S.finish()
o, why = act(S.go)
eq(o, nil, "奖金没领之前不能再摇"); eq(why, "pending"); eq(n("money.pay"), 1, "不扣钱")
local amount, symbol = act(S.claim)
eq(amount, 1000, "领奖"); eq(symbol, 1, "领奖时知道是三个 XO"); eq(stub.money, 1050, "领了才到账"); eq(S.prize(), 0, "领完清掉"); eq(n("money.give"), 1)
amount, symbol, why = act(S.claim)
eq(amount, nil, "没有奖金可领"); eq(why, "none"); eq(stub.money, 1050)

reset(); stub.money = 100; store.set("slots_free", 0); stub.given = 199500; stub.random = { 0 }
o = act(S.go)
eq(S.prize(), 1000, "奖金记着"); eq(stub.money, 50, "扣掉的钱不退")
amount, symbol, why = act(S.claim)
eq(amount, nil, "额度不够时领不出"); eq(why, "blocked"); eq(S.prize(), 1000, "奖金还记着"); eq(n("money.give"), 1, "只试一次")
stub.given = 0
amount, symbol = act(S.claim)
eq(amount, 1000, "额度恢复后还能领到"); eq(symbol, 1)
eq(S.symbol(), 0, "领完清掉"); eq(stub.money, 1050)

reset(); stub.money = 200; store.set("slots_free", 0); stub.given = 199980; stub.random = { ROLL.pair }
o = act(S.go)
eq(o.kind, "pair"); eq(S.prize(), 50, "退不回去的钱也记着"); eq(S.symbol(), 0, "这不是三个相同的奖，不弹窗"); eq(stub.money, 150)
eq(S.concealed(), 0, "没退回去的没什么可藏")

reset(); stub.money = 100; store.set("slots_free", 0); stub.random = { ROLL.lose, 99 }
o, why = timed(S.go)
eq(o, nil, "定时器里不能扣钱"); eq(why, "blocked"); eq(stub.money, 100)
eq(S.is_spinning(), false, "扣不成不置滚动标志"); eq(#stub.random, 2, "扣钱被挡时不抽结果")

reset(); stub.money = 100; store.set("slots_free", 0); stub.random = { 0 }
act(S.go); S.finish()
amount, symbol, why = timed(S.claim)
eq(amount, nil, "定时器里不能发奖金"); eq(why, "blocked"); eq(S.prize(), 1000, "没发出去，奖金还记着")

reset(); stub.money = 100; store.set("slots_free", 0); stub.random = { ROLL.lose, 99 }
act(S.go); eq(S.is_spinning(), true); S.finish(); eq(S.is_spinning(), false, "演完解除滚动")
act(S.go); eq(S.is_spinning(), true); S.reset(); eq(S.is_spinning(), false, "窗口打开时解除滚动")

reset(); stub.money = 100; store.set("slots_free", 0); stub.random = { ROLL.lose, 99 }
act(S.go); stub.phase = "post"
o, why = act(S.go)
eq(o, nil, "演出中灾难到来"); eq(why, "closed"); eq(n("money.pay"), 1, "不再扣钱")

reset(); stub.money = 100; store.set("slots_free", 0); stub.random = { 0 }
act(S.go); S.finish()
act(function() S.sync("slot_machine") end)
eq(last_set("slot_machine", "pending"), 1000, "待领的奖金写进窗口"); eq(last_set("slot_machine", "ready"), false, "没领之前不能摇")
eq(last_set("slot_machine", "free"), false, "待领时也不显示免费摇")
act(S.claim)
act(function() S.sync("slot_machine") end)
eq(last_set("slot_machine", "pending"), 0); eq(last_set("slot_machine", "ready"), true, "领完可以再摇")
math.random, money.pay, money.give = real_random, real_pay, real_give
