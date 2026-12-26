local T, R, S, C = require("slots.table"), require("slots.reels"), require("slots.spin"), require("slots.cabinet")
local W = "slot_machine"
local finishes = 0
local real_finish = S.finish
S.finish = function() finishes = finishes + 1; return real_finish() end
local pays, gives = 0, 0
local real_pay, real_give = money.pay, money.give
money.pay = function(k) pays = pays + 1; return real_pay(k) end
money.give = function(k) gives = gives + 1; return real_give(k) end
on_ui_hook = function(e) R.on_timer(e) end
local function last(path) return last_set(W, path) end
local function fx()
  local t = {}
  for _, c in ipairs(called("ui.fx")) do t[#t + 1] = c[2] .. ":" .. tostring(c[3].level or c[3].node) end
  return table.concat(t, ",")
end
local function start(r) act(function() R.start(W, T.roll(r)) end) end
local function sound() return called("sound.play")[#called("sound.play")][1] end
local function ticks(k) for _ = 1, k do tick() end end
local function lit() return art_count("circle", { y = C.BULB_Y, fill = C.COLORS.on }) end
local function marquee()
  for _, op in ipairs(art_ops()) do
    if op.op == "text" and op.y == 36 then return op.text end
  end
end

reset(); act(function() R.on_open(W) end)
eq(pending_count(), 0, "没在摇时画面静止，不挂定时器：一直在变的画布会让点击作废")
deep(payline(), { "apple", "apple", "apple" }, "打开时中奖线上是三个苹果")
eq(art_count("tri"), 0, "没中奖时没有中奖线"); eq(lit(), 16, "灯常亮"); eq(marquee(), C.TITLE, "灯箱上是标题")
eq(art_count("circle", { y = C.BULB_Y }), C.BULBS, "一排灯泡")

reset(); stub.random = { 3, 1, 1 }; start(ROLL.lose)
eq(pending_count(), 1); eq(called("ui.after")[1][2], R.TICK_MS, "每 33 毫秒一帧"); eq(pending_tag(), "spin")
eq(sound(), "official:coin", "摇的时候响付钱声"); eq(last("ready"), false, "滚动中置灰"); eq(last("msg"), 0)
deep(payline(), { "apple", "apple", "apple" }, "起转的第一帧还停在上一次的图案上")
ticks(20); eq(pending_count(), 1, "每帧只留一个"); eq(last("msg"), 0, "滚动中不显示结果"); eq(finishes, 0, "没演完不调 finish")
eq(at_line(1), nil, "第一个滚轮 660 毫秒时还在转")
ticks(37); eq(finishes, 0, "第 57 帧（1881 毫秒）还没结束")
tick(); eq(finishes, 1, "第 58 帧（1914 毫秒）结束，一共 58 帧")
eq(pays, 0, "定时器里不扣钱"); eq(gives, 0, "定时器里不发钱"); eq(last("msg"), 0, "没中：卡片回到待机提示，不弹卡片"); eq(last("ready"), true, "演完恢复")
eq(sound(), "official:cancel"); eq(fx(), "", "没中：没有特效"); eq(finishes, 1, "演完调一次 finish")
eq(last("cash"), 0, "结果出来时现金显示追上真实余额")
local shown = called("hint.show")[#called("hint.show")]
eq(shown[1], "slots_lose", "没中：飘一行游戏提示"); eq(#shown, 1, "没中的提示不带数字")
deep(payline(), { "grape", "xo", "melon" }, "停在中奖线上的就是抽到的三个")
eq(pending_count(), 0, "没中时画面静止，不挂定时器"); eq(lit(), 16, "灯回到常亮")

reset(); stub.random = { 10, 3, 2 }; act(function() R.start(W, T.roll(ROLL.pair)) end)
ticks(41); eq(at_line(1), "grape", "第一个滚轮 1.35 秒停稳"); eq(at_line(2), nil, "第二个还在转")
ticks(13); eq(at_line(2), "melon", "第二个 1.74 秒停稳"); eq(at_line(3), nil, "第三个还在转")
eq(art_count("tri"), 0, "一对在后两个时不吊胃口")
ticks(4); deep(payline(), { "grape", "melon", "melon" }, "两个相同"); eq(last("msg"), 0, "两个相同：卡片回到待机提示")
eq(fx(), "flash:nil"); eq(sound(), "official:confirm")
shown = called("hint.show")[#called("hint.show")]
eq(shown[1], "slots_pair", "两个相同：飘一行游戏提示"); eq(shown[2], 50, "提示里带上退回的钱")
eq(art_count("tri"), 2, "中奖后中奖线亮着"); eq(lit(), 16, "中奖后灯全亮")
eq(last("cash"), stub.money, "两个相同：提示出来的那一刻才显示退回的 50")
eq(pending_count(), 1, "挂一个定时器让高亮熄灭"); eq(pending_tag(), "hold"); eq(called("ui.after")[#called("ui.after")][2], R.HOLD_MS)
tick(); eq(art_count("tri"), 0, "两秒多后高亮熄灭"); eq(lit(), 16, "灯回到常亮"); eq(pending_count(), 0, "之后不再挂定时器")

reset(); finishes = 0; stub.random = { 10, 1, 2 }; act(function() R.start(W, T.roll(ROLL.pair)) end)
ticks(54)
eq(at_line(1), "melon"); eq(at_line(2), "melon", "前两个成对"); eq(at_line(3), nil, "第三个还在转")
eq(art_count("tri"), 2, "吊胃口：中奖线亮起"); eq(lit(), 16, "灯齐闪")
ticks(30); eq(finishes, 0, "悬念到第 84 帧还没结束")
tick(); eq(finishes, 1, "第 85 帧（2805 毫秒）结束")
deep(payline(), { "melon", "melon", "grape" }, "第三个停在别的图案上"); eq(last("msg"), 0)

reset(); finishes = 0; stub.money, stub.random = 1000, { 0 }; store.set("slots_free", 0)
local o = act(S.go)
act(function() R.start(W, o) end); ticks(85)
deep(payline(), { "xo", "xo", "xo" }, "三个 XO"); eq(last("msg"), 4); eq(last("prize"), 1000)
eq(fx(), "coins:l,confetti:l,pop:r_jackpot"); eq(called("ui.play")[1][2], "rays", "大奖换放射光"); eq(sound(), "official:reward")
eq(S.prize(), 1000, "摇完奖金还记着，没发"); eq(S.symbol(), 1); eq(stub.money, 950, "点下去只扣了成本")
eq(art_count("tri"), 2, "奖金没领之前中奖线一直亮着"); eq(lit(), 16, "大奖后灯全亮")
eq(pending_count(), 0, "不挂定时器：高亮等领奖时才熄"); eq(marquee(), "$1,000", "灯箱换成奖金数字")
local amount = act(S.claim)
eq(amount, 1000, "点了才发"); eq(stub.money, 1950, "领了才到账")
act(function() R.on_claim(W) end)
eq(art_count("tri"), 0, "领完高亮熄灭"); eq(marquee(), C.TITLE, "灯箱换回标题")
eq(called("ui.fx")[#called("ui.fx")][3].node, "r_paid", "到账提示弹一下")

reset(); store.set("slots_prize", 50); stub.random = { 10, 3, 2 }
act(function() R.start(W, T.roll(ROLL.pair)) end); ticks(58)
eq(last("msg"), 7, "退不回去的钱提示第 7 种"); eq(last("prize"), 50); eq(marquee(), "$50")
eq(pending_count(), 0, "待领时高亮不熄"); eq(fx(), "flash:nil,pop:r_unpaid", "特效照播")
eq(#called("hint.show"), 0, "记着待领的不飘字")

reset(); finishes = 0; o = T.roll(ROLL.lose); o.free = true
act(function() R.start(W, o) end)
eq(sound(), "official:click", "免费那一次不响付钱音")
eq(last("msg"), 6, "免费的那次滚动中提示免费"); ticks(58)
eq(finishes, 1, "没中的演完也调一次 finish")

reset(); stub.money, stub.random = 1000, { ROLL.pair, 10, 3, 2 }; store.set("slots_free", 0)
o = act(S.go)
act(function() R.start(W, o) end); ticks(58)
eq(pending_tag(), "hold", "两个相同摇完挂着熄灯的定时器")
stub.random = { 0 }
o = act(S.go)
act(function() R.start(W, o) end); deep(payline(), { "grape", "melon", "melon" }, "第二次摇从上一次的结果起转")
eq(pending_count(), 2, "上次的高亮定时器还挂着"); tick(); eq(pending_count(), 1, "摇奖时到点的高亮定时器被忽略，不再续挂"); eq(pending_tag(), "spin")
ticks(85); eq(pending_count(), 0, "三个相同摇完不挂定时器"); eq(S.prize(), 1000)
deep(payline(), { "xo", "xo", "xo" })

reset(); finishes = 0; stub.money, stub.random = 1000, { ROLL.melon }; store.set("slots_free", 0)
o = act(S.go)
local real_fx = ui.fx
ui.fx = function() error("ui.fx: boom") end
act(function() R.start(W, o) end)
eq(pcall(ticks, 85), false, "特效报错时错误照样报出来")
ui.fx = real_fx
eq(last("msg"), 3, "特效报错也先写好结果提示"); eq(last("prize"), 400)
eq(last("ready"), false, "没领奖之前摇奖按钮是灰的"); eq(finishes, 1, "特效报错也算演完"); eq(S.prize(), 400)

local board = DATA.get("windows", "windows:slot_machine").root.children[1]
eq(board.hit, nil, "面板不可点：没有悬浮高亮框"); eq(board.tip, nil, "面板没有悬浮提示")
reset(); stub.phase = "post"; act(function() R.on_open(W) end)
eq(pending_count(), 0, "灾后不挂定时器"); eq(lit(), 0, "灯全灭"); deep(payline(), { "apple", "apple", "apple" })
S.finish = real_finish
money.pay, money.give = real_pay, real_give
