reset()
eq(1 / 2, 0.5, "数字是双精度")
eq(io, nil, "没有 io"); eq(os, nil, "没有 os"); eq(load, nil, "没有 load")
eq(attr.get(actor.player(), "morale"), 80, "读接口")
attr.add(actor.player(), "morale", -50); attr.add(actor.player(), "morale", -50)
eq(stub.attrs.morale, 0, "夹在 0")
local ok = pcall(attr.add, actor.player(), "morale", -999)
eq(ok, false, "单次超过 50 报错")
ok = pcall(attr.add, actor.player(), "morale", 1.5)
eq(ok, false, "小数报错")
stub.attrs.stamina, stub.attr_rate.stamina = 40, 2.5
eq(attr.add(actor.player(), "stamina", -8), -20, "按倍率放大，返回实际变化量")
eq(pcall(require, "fixtures.bad_slash"), false, "// 必须加载失败")
eq(pcall(require, "fixtures.bad_os"), false, "os 必须是 nil")

handlers = {}
event.on("day_start", function(e)
  for i = 1, 4 do buff.add(actor.player(), "buff:x" .. i) end
end)
eq(pcall(fire, "day_start", { day = 2 }), false, "一次事件 4 次 buff.add 必须报错")

handlers = {}
event.on("hour_start", function(e)
  for i = 1, 5 do attr.add(actor.player(), "morale", 1) end
end)
eq(pcall(fire, "hour_start", { day = 2, hour = 1 }), true, "一次事件 5 次 attr.add 刚好")
handlers = {}
event.on("hour_start", function(e)
  for i = 1, 6 do attr.add(actor.player(), "morale", 1) end
end)
eq(pcall(fire, "hour_start", { day = 2, hour = 1 }), false, "第 6 次 attr.add 报错")
handlers = {}
event.on("hour_start", function(e)
  for i = 1, 6 do attr.add(actor.player(), "morale", 10) end
end)
eq(pcall(fire, "hour_start", { day = 2, hour = 1 }), false, "同一属性一次事件累计超过 50 报错")

handlers = {}
event.on("hour_start", function(e)
  for i = 1, 3 do hint.show("keep_day", 1, 1) end
end)
eq(pcall(fire, "hour_start", { day = 2, hour = 1 }), true, "一次事件 3 条飘字刚好")
handlers = {}
event.on("hour_start", function(e)
  for i = 1, 4 do hint.show("keep_day", 1, 1) end
end)
eq(pcall(fire, "hour_start", { day = 2, hour = 1 }), false, "第 4 条飘字报错")
eq(pcall(hint.show, "nope"), false, "没声明的文本 key 报错")
eq(pcall(hint.show, "keep_day", nil), false, "不能传 nil")

eq(pcall(ui.set, "pact_widget", "show", 1), false, "写窗口没用到的路径报错")
eq(pcall(ui.set, "pact_widget", "keep", 3), true, "写用到的路径可以")
local rows = {}
for i = 1, 11 do rows[i] = {} end
eq(pcall(ui.set, "pact_panel", "log", rows), false, "列表超过 maxRows 报错")

stub.bag_space = 0
inv.add("item:pact_ration", 2, { drop = true })
eq(#stub.ground, 2, "背包满了，带 drop 的掉在脚边")
eq(inv.add("item:pact_ration", 2), 0, "不带 drop 的放不下就不给")
eq(name.get("item", 2110), nil, "取不到名字返回 nil")
