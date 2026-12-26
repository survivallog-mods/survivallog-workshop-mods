local hook, hits = on_ui_hook, {}
reset(); eq(stub.money, 0, "默认没钱"); eq(stub.given, 0, "今天还没给过"); eq(player.money(), 0)

eq(select(2, money.pay(50)), "blocked", "事件外不能扣钱")
eq(pcall(money.pay, 0), false, "金额必须是正整数")
eq(pcall(money.give, 1.5), false, "金额必须是整数")

stub.money = 100
act(function() eq(money.pay(50), true, "点击里能扣钱") end)
eq(stub.money, 50, "扣了 50"); eq(called("money.pay")[1][1], 50)
act(function() eq(select(2, money.pay(51)), "not_enough", "钱不够") end); eq(stub.money, 50, "不够时一分不扣")
eq(called("money.pay")[2][1], 51, "钱不够的那次也记")

stub.money = 1000
eq(pcall(act, function() for _ = 1, 3 do money.pay(1); money.give(1) end end), false, "一次调用合计超过 4 次报错")
eq(select(2, money.pay(1)), "blocked", "出错后情境已清掉")
act(function() eq(money.pay(1), true, "换一次调用重新计数") end)

stub.given = 199000
act(function()
  eq(select(2, money.give(5000)), "blocked", "超过每日额度一分不给")
  eq(money.give(1000), true); eq(money.give_left(), 0, "额度用完")
end)
eq(called("money.give")[#called("money.give") - 1][1], 5000, "被额度挡住的那次也记")

eq(select(2, ui.after("slot_machine", 80, "spin")), "blocked", "事件外不能挂定时器")
eq(pcall(ui.after, "slot_machine", 15, "spin"), false, "间隔太短报错")
act(function() for _ = 1, 8 do eq(ui.after("slot_machine", 80, "spin"), true) end end)
eq(pending_count(), 8, "挂上了 8 个")
eq(pcall(act, function() for _ = 1, 9 do ui.after("slot_machine", 80, "spin") end end), false, "一次调用最多挂 8 个")
act(function() eq(select(2, ui.after("slot_machine", 80, "spin")), "blocked", "挂满 16 个") end)

on_ui_hook = function(e)
  hits[#hits + 1] = e.open and "open" or e.node
  if e.node == "a" then ui.after("slot_machine", 80, "a2") end
  money.pay(1)
end
local hook2 = on_ui_hook
reset(); eq(on_ui_hook == hook2, true, "reset 不动钩子"); stub.money = 100
act(function() ui.after("slot_machine", 80, "a"); ui.after("slot_machine", 80, "b") end)
eq(tick(), true, "触发一个"); eq(hits[1], "a", "先挂的先触发"); eq(stub.money, 100, "定时器里不能扣钱")
eq(pending_count(), 2, "定时器里可以接着挂")
eq(run_timers(), 2, "剩下的两个"); eq(tick(), false, "没有挂着的了")
act(function() ui.after("slot_machine", 80, "c") end)
open_window()
eq(pending_count(), 0, "关窗清掉定时器"); eq(hits[#hits], "open", "关窗后再打开")
click("spin"); eq(hits[#hits], "spin", "点击情境带着节点调钩子")

event.on("game_start", function()
  eq(select(2, money.pay(1)), "blocked", "世界事件里不能扣钱")
  eq(select(2, ui.after("slot_machine", 80, "x")), "blocked", "世界事件里不能挂定时器")
end)
fire("game_start", {}); eq(pending_count(), 0, "世界事件里挂不上定时器")

on_ui_hook = function(e) ui.after("slot_machine", 80, "loop") end
act(function() ui.after("slot_machine", 80, "loop") end)
local ok, err = pcall(run_timers)
eq(ok, false, "永远不停的定时器会被保险丝拦下")
eq(tostring(err):find("run_timers: too many ticks", 1, true) ~= nil, true, "报的是保险丝")
eq(pending_count(), 0, "保险丝断开后队列清空")
on_ui_hook = hook
eq(last_set("slot_machine", "msg"), nil, "没写过的路径返回 nil")

act(function() ui.play("slot_machine", "rays", { color = "gold" }); sound.play("official:coin") end)
eq(called("ui.play")[1][2], "rays"); eq(called("sound.play")[1][1], "official:coin")
