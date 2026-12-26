local T = require("slots.table")
eq(T.COST, 50); eq(T.TOTAL, 10000)
eq(T.SYMBOLS[1], 2915, "XO"); eq(T.SYMBOLS[6], 2533, "草莓")
deep(T.SYMBOLS, { 2915, 2539, 2551, 2125, 2127, 2533 }, "六个图案按贵到贱")
deep(T.TRIPLE_W, { 150, 350, 500, 900, 1500, 2700 }, "三个一样的权重")
deep(T.TRIPLE_PAY, { 1000, 400, 300, 250, 150, 100 }, "三个一样的奖金")
deep(T.PAIR_SYMBOL_W, { 0, 10, 20, 80, 150, 240 }, "两个相同露出一对的权重")
eq(T.PAIR_W, 2000); eq(T.PAIR_PAY, 50)
for i = 2, 6 do
  eq(T.TRIPLE_PAY[i] < T.TRIPLE_PAY[i - 1], true, "奖金从 XO 到草莓逐级降低")
  eq(T.TRIPLE_W[i] > T.TRIPLE_W[i - 1], true, "越贵的越稀有：概率逐级升高")
end

reset(); stub.random = { 7 }
for _, r in ipairs({ 0, 20, 50, 110, 250, 490, 940, 3940, 9999 }) do T.roll(r) end
eq(#stub.random, 1, "roll 不抽随机数")

local function sym(r) return (T.roll(r)).sym end
eq(sym(149), 1, "0 到 149 是三个 XO"); eq(T.roll(149).pay, 1000)
eq(sym(150), 2, "150 起是西瓜"); eq(sym(499), 2)
eq(sym(500), 3); eq(sym(999), 3)
eq(sym(1000), 4); eq(sym(1899), 4)
eq(sym(1900), 5); eq(sym(3399), 5)
eq(sym(3400), 6); eq(sym(6099), 6); eq(T.roll(6099).kind, "triple")
eq(T.roll(6100).kind, "pair"); eq(T.roll(8099).kind, "pair"); eq(T.roll(6100).pay, 50)
eq(T.roll(8100).kind, "lose"); eq(T.roll(9999).kind, "lose"); eq(T.roll(9999).pay, 0)

local w, ev = T.PAIR_W, T.PAIR_W * T.PAIR_PAY
for i = 1, 6 do w = w + T.TRIPLE_W[i]; ev = ev + T.TRIPLE_W[i] * T.TRIPLE_PAY[i] end
eq(T.TOTAL - w, 1900, "未中占 1900")
eq(ev / T.TOTAL, 126, "平均回报 126：用户定的彩蛋小游戏，不计较回报")
local tw = 0; for i = 1, 6 do tw = tw + T.TRIPLE_W[i] end
eq(tw, 6100, "三个一样的权重合计"); eq(tw / T.TOTAL, 0.61, "三个一样 61%，整体中奖率过六成")

local seed, n, triple, total = 20261222, 1000000, 0, 0
local function rnd() seed = seed * 48271 % 2147483647; return seed end
for _ = 1, n do
  local o = T.roll(rnd() % 10000)
  total = total + o.pay
  if o.kind == "triple" then triple = triple + 1 end
end
eq(math.abs(triple / n - 0.61) < 0.002, true, "模拟一百万次：三个一样的频率")
eq(math.abs(total / n - 126) < 0.5, true, "模拟一百万次：平均回报")

local args = {}
local real_random = math.random
math.random = function(m, n) args[#args + 1] = { m, n }; return real_random(m, n) end

reset()
stub.random = { 99, 99, 99 }
deep(T.reels(T.roll(0)), { 1, 1, 1 }, "三个 XO 原样显示")
eq(#stub.random, 3, "三个一样时不抽随机数")
stub.random = { 261, 2, 1, 99 }
deep(T.reels(T.roll(6100)), { 6, 1, 6 }, "两个相同：一对草莓夹一个 XO")
eq(#stub.random, 1, "两个相同正好抽三次"); eq(stub.random[1], 99, "哨兵还在")
deep(args, { { 1, 500 }, { 1, 3 }, { 1, 5 } }, "两个相同的抽取范围")
args = {}
stub.random = { 10, 3, 5 }
deep(T.reels(T.roll(6100)), { 6, 2, 2 }, "两个相同：一对西瓜，第三个是草莓")
stub.random = { 11, 1, 1 }
deep(T.reels(T.roll(6100)), { 3, 3, 1 }, "11 起是葡萄")
stub.random = { 31, 1, 1 }
deep(T.reels(T.roll(6100)), { 4, 4, 1 }, "31 起是香蕉")
stub.random = { 111, 1, 1 }
deep(T.reels(T.roll(6100)), { 5, 5, 1 }, "111 起是苹果")
stub.random = { 500, 1, 1 }
deep(T.reels(T.roll(6100)), { 6, 6, 1 }, "500 还是草莓")
stub.random = { 261, 1, 3 }
deep(T.reels(T.roll(6100)), { 6, 6, 3 }, "第三个图案取剩下里的第 3 个")
args = {}
stub.random = { 4, 2, 3, 99 }
deep(T.reels(T.roll(8100)), { 4, 2, 5 }, "未中：三个互不相同")
eq(#stub.random, 1, "未中正好抽三次"); eq(stub.random[1], 99, "哨兵还在")
deep(args, { { 1, 6 }, { 1, 5 }, { 1, 4 } }, "未中的抽取范围")
math.random = real_random
eq(T.PAIR_SYMBOL_W[1], 0, "XO 永远不成对")
local s = 0; for i = 1, 6 do s = s + T.PAIR_SYMBOL_W[i] end; eq(s, 500)
