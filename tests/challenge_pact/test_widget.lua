local W = require("pact.widget")
local St = require("pact.state")
local L = require("pact.ledger")

reset()
eq(W.values().ck, 0, "没立约时没有内容")
St.sign("vegetarian")
eq(W.values().keep, 0, "窗口期也还没有进度")
activate("vegetarian")
for d = 1, 6 do L.mark(d, "keep", 0) end      -- 守约 6 天，三档
stub.day = 7; stub.hour = 9
deep(W.values(), { ck = 1, keep = 6, tier = 3, today = 1, bbreak = 0, prog = 1, prog_max = 5 })
L.mark_break(7, 10)
eq(W.values().today, 2, "今天破戒了"); eq(W.values().bbreak, 1)
reset()
activate("nodefense"); stub.day = 30
for d = 1, 40 do L.mark(d, "keep", 0) end
eq(W.values().tier, 5); eq(W.values().prog_max, 1, "五档进度条写死满")

reset()
activate("vegetarian")
W.open()
eq(stub.ui_open[#stub.ui_open][1], "pact_widget"); eq(stub.ui_open[#stub.ui_open][2].ck, 1)
W.refresh()
local seen = {}
for _, call in ipairs(stub.ui_set) do seen[call[2]] = true end
eq(seen.keep and seen.tier and seen.today and seen.bbreak and seen.prog and seen.prog_max and seen.ck, true, "刷新写了全部字段")
eq(seen.show, nil, "刷新时不写窗口没用到的路径")
eq(stub.ui_open[#stub.ui_open][2].show, nil, "打开时也不写")
