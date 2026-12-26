local function last(path) return last_set("slot_machine", path) end
local function n(name) return #called(name) end

reset()
open_window()
eq(last("msg"), 0); eq(last("prize"), 0); eq(last("free"), true, "没有记录时第一次免费"); eq(last("ready"), true); eq(last("pending"), 0)
deep(payline(), { "apple", "apple", "apple" }, "打开时中奖线上是三个苹果")
eq(pending_count(), 0, "没在摇时不挂定时器"); eq(last("cash"), 0)
eq(last("msg"), 0, "没提示时卡片收起")

reload_main(); fire("game_start", {})
eq(store.get("slots_free"), 1, "新开局重置免费")
store.set("slots_free", 0); fire("game_start", {}); eq(store.get("slots_free"), 1, "再开一轮还是免费")

reset(); stub.money = 200; store.set("slots_free", 0); stub.random = { ROLL.lose, 4, 2, 3 }
open_window(); eq(last("free"), false, "用过之后显示收费按钮")
click("spin")
eq(stub.money, 150, "扣了 50"); eq(n("money.pay"), 1); eq(last("ready"), false, "滚动中置灰"); eq(pending_count(), 1)
eq(last("cash"), 150, "点下去就显示扣掉的钱")
click("spin")
eq(stub.money, 150, "连点不重复扣"); eq(n("money.pay"), 1); eq(pending_count(), 1, "也不多挂定时器")
eq(last("msg"), 0, "滚动中不提示")
run_spin()
eq(last("msg"), 0, "没中：不留卡片文字"); eq(last("ready"), true); eq(#stub.random, 0, "随机数全部用完"); eq(last("cash"), 150); eq(pending_count(), 0, "没中，演完不挂定时器")

reset(); stub.money = 200; store.set("slots_free", 0); stub.random = { ROLL.melon }
open_window(); click("spin")
eq(stub.money, 150, "点下去只扣成本"); eq(last("ready"), false, "滚动中置灰"); run_spin()
eq(last("msg"), 3, "摇完卡片提示中了"); eq(last("prize"), 400); eq(stub.money, 150, "摇完还没到账"); eq(#stub.ui_open, 0, "滚轮停稳时不自己弹窗")
eq(last("pending"), 400, "「收下奖金」的按钮出现"); eq(last("ready"), false, "没领之前不能摇")
click("spin"); eq(n("money.pay"), 1, "没领之前点了也不摇")
click("claim"); eq(stub.money, 550, "点了才到账"); eq(last("msg"), 8, "提示已到账"); eq(last("cash"), 550, "领奖后显示新余额")
eq(last("pending"), 0, "按钮消失"); eq(last("ready"), true, "可以再摇")
deep(stub.ui_open[#stub.ui_open], { "slot_result", { prize = 400, sym = 2 } }, "领奖时弹出中奖窗口")
click("claim"); eq(stub.money, 550, "再点没有"); eq(#stub.ui_open, 1, "再点不再弹")

reset(); stub.money = 200; store.set("slots_free", 0); stub.random = { ROLL.melon }
open_window(); click("spin"); run_spin()
open_window()
eq(last("msg"), 3, "重新打开还提示有奖金没领"); eq(last("prize"), 400); eq(last("pending"), 400); eq(last("ready"), false)
click("claim"); eq(stub.money, 550, "重新打开也能领")

reset(); stub.money = 200; store.set("slots_free", 0); stub.random = { 0 }
open_window(); click("spin"); run_spin(); open_window()
eq(last("msg"), 4, "大奖没领，重新打开还是大奖提示"); eq(last("prize"), 1000)
click("claim"); eq(stub.money, 1150)
deep(stub.ui_open[#stub.ui_open], { "slot_jackpot", { prize = 1000 } }, "三个 XO 领奖时弹出大奖窗口（它的数据里只用到奖金）")

reset(); stub.money = 200; store.set("slots_free", 0); stub.random = { ROLL.pair, 10, 3, 2 }
open_window(); click("spin")
eq(stub.money, 200, "两个相同：钱当场退回，净额不变"); eq(last("cash"), 150, "但窗口里先显示扣掉的 50")
run_spin(); eq(last("cash"), 200, "滚轮停稳、提示出来时才显示退回"); eq(last("msg"), 0)

reset(); stub.money = 200; stub.random = { ROLL.pair, 10, 3, 2 }
open_window(); click("spin_free")
eq(stub.money, 250, "免费摇的两个相同照样给 50（和以前一样）"); eq(last("cash"), 200, "点下去时余额看着没变")
run_spin(); eq(last("cash"), 250, "停稳后才显示多出来的 50")

reset(); stub.money = 200; store.set("slots_free", 0); stub.given = 199980; stub.random = { ROLL.pair, 10, 3, 2 }
open_window(); click("spin"); run_spin()
eq(last("cash"), 150, "退不回去的：显示的就是真实余额，少了 50"); eq(last("msg"), 7)
stub.given = 0; click("claim"); eq(stub.money, 200); eq(last("cash"), 200)

reset(); stub.money = 0; stub.random = { ROLL.lose, 4, 2, 3 }
open_window(); click("spin_free")
eq(stub.money, 0, "免费不扣钱"); eq(store.get("slots_free"), 0); eq(last("msg"), 6, "滚动中提示这一次免费")
run_spin(); eq(last("free"), false, "之后不再免费")

reset(); stub.money = 49; store.set("slots_free", 0)
open_window(); click("spin")
eq(last("msg"), 5, "钱不够"); eq(stub.money, 49); eq(pending_count(), 0, "钱不够时不多挂定时器")

reset(); stub.phase = "post"; stub.money = 500
open_window(); eq(last("ready"), false, "灾后置灰"); eq(last("cash"), 500)
click("spin"); eq(stub.money, 500); eq(n("money.pay"), 0); eq(pending_count(), 0, "灾后点了什么都不发生")
eq(last("msg"), 0, "灾后点了什么都不提示")

reset(); stub.money = 500; store.set("slots_free", 0); stub.random = { ROLL.lose, 4, 2, 3 }
open_window(); click("spin")
for _ = 1, 5 do tick() end
open_window()
eq(last("ready"), true, "滚动中关窗再开，按钮恢复"); eq(pending_count(), 0, "旧定时器作废，重新打开也不挂")
eq(last("msg"), 0)

reset()
on_ui_hook = function(e) return require("slot_prize").on_ui(e) end
act(on_ui_hook, { win = "slot_jackpot", open = true })
local fx = {}
for _, c in ipairs(called("ui.fx")) do fx[#fx + 1] = c[2] .. ":" .. tostring(c[3].level or c[3].color) end
deep(fx, { "coins:l", "confetti:l", "flash:gold" }, "大奖窗口打开时：满屏金币、彩纸、金色闪光")
eq(called("sound.play")[1][1], "official:reward", "大奖窗口有自己的音效")
on_ui_hook = function(e) return require("slot_machine").on_ui(e) end
eq(TEXTS.slots_lose, true, "没中的飘字在文案块里声明过"); eq(TEXTS.slots_pair, true, "两个相同的飘字在文案块里声明过")

reset(); stub.money = 500; store.set("slots_free", 0)
open_window(); click("paytable")
eq(n("money.pay"), 0, "奖励一览按钮没有脚本动作，脚本什么都不做")
eq(#stub.ui_open, 0, "从不自己弹窗")
