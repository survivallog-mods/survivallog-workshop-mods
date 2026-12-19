local St = require("pact.state")
local L = require("pact.ledger")

reset(); stub.day = 0; stub.hour = 3; stub.phase = "pre"
reload_main()
fire("game_start", { turn = 0, reason = "new" })
fire("hour_start", { day = 0, hour = 3 })
eq(stub.ui_open[1][1], "pact_sign", "弹了立约页"); eq(stub.ui_open[1][2].pick, 3)

reset(); stub.day = 30; stub.hour = 9; stub.phase = "post"
reload_main()
fire("hour_start", { day = 30, hour = 9 })
eq(#stub.ui_open, 0, "旧档不弹")

reset(); activate("vegetarian")
stub.day = 1; stub.hour = 9; stub.phase = "post"
reload_main()
fire("hour_start", { day = 1, hour = 9 })
eq(St.get().st, "active", "灾后第一天的平常读档，契约还在")
eq(#stub.ui_open, 1, "只开了小部件"); eq(stub.ui_open[1][1], "pact_widget", "不弹立约页")

reset(); activate("vegetarian")
stub.day = 9; stub.hour = 9; stub.phase = "post"
L.mark(5, "keep", 0); L.set_marker(5)
stub.day = 1; stub.hour = 0
reload_main()
fire("hour_start", { day = 1, hour = 0 })
eq(St.get(), nil, "当成新一轮"); eq(stub.ui_open[1][1], "pact_sign")
require("pact.windows").on_ui({ win = "pact_sign", node = "sign" })
eq(St.get().st, "active")
stub.day = 2; stub.hour = 0
fire("day_start", { day = 2 })
eq(L.marker(), 2, "新一轮重新数，不被上一轮的标记卡住")
eq(L.get(1).v, "keep", "灾后立约立即生效，第 1 天照常结算")

reset(); activate("vegetarian")
stub.day = 20; stub.hour = 5; stub.phase = "post"
St.push_log("keep", 19, 5)
stub.day = 10; stub.hour = 0
reload_main()
eq(#St.get().log, 0, "翻回去之后，未来的日志清掉")

reset(); stub.day = 0; stub.hour = 3; stub.phase = "pre"
reload_main()
fire("game_start", { turn = 0, reason = "new" }); fire("hour_start", { day = 0, hour = 3 })
require("pact.windows").on_ui({ win = "pact_sign", node = "pick_vegetarian" })
require("pact.windows").on_ui({ win = "pact_sign", node = "sign" })
eq(St.get().st, "window")
stub.phase = "post"; stub.day = 1; stub.hour = 0
fire("day_start", { day = 1 })
eq(St.get().st, "active", "灾变那一刻生效")
eq(stub.ui_open[#stub.ui_open][1], "pact_widget", "小部件打开了")
for d = 2, 4 do
  stub.day = d; stub.hour = 0; fire("day_start", { day = d })
  stub.hour = 1; fire("hour_start", { day = d, hour = 1 })
end
eq(L.streaks().keep, 3)
stub.items = { [2110] = { kind = "food", sub = 2 } }
fire("item_used", { item = 2110, used_up = true })
eq(L.get(4).v, "break", "吃了肉"); eq(stub.attrs.morale, 70); eq(L.streaks().keep, 0)
stub.day = 5; stub.hour = 0; fire("day_start", { day = 5 })
stub.hour = 1; fire("hour_start", { day = 5, hour = 1 })
eq(L.streaks().keep, 0, "破戒那天不算守约")
stub.day = 6; stub.hour = 0; fire("day_start", { day = 6 })
stub.hour = 1; fire("hour_start", { day = 6, hour = 1 })
eq(L.streaks().keep, 1, "重新开始数")

reset(); reload_main()
stub.day = 1; stub.hour = 10; stub.phase = "post"
fire("hour_start", { day = 1, hour = 10 })
eq(#stub.ui_open, 0, "没有灾前阶段的旧档也不弹")
St.sign("goout")
fire("explore_start", {})
stub.day = 2; stub.hour = 0
fire("day_start", { day = 2 })
eq(St.get().st, "active"); eq(L.marker(), 2)
eq(L.get(1).v, "keep", "灾后立约当天生效，当天出门算守约")
stub.day = 3; stub.hour = 0
fire("day_start", { day = 3 })
eq(L.get(2).v, "break", "生效以后整天没出门才算")

reset(); stub.day = 0; stub.hour = 3; stub.phase = "pre"
reload_main()
fire("game_start", { turn = 0, reason = "new" }); fire("hour_start", { day = 0, hour = 3 })
require("pact.windows").on_ui({ win = "pact_sign", node = "pick_vegetarian" })
require("pact.windows").on_ui({ win = "pact_sign", node = "sign" })
eq(St.get().st, "window")
stub.phase = "post"; stub.day = 0; stub.hour = 8
reload_main()
eq(St.get().st, "active", "进灾后第 1 天（day=0）加载阶段立即激活")
eq(stub.ui_open[#stub.ui_open][1], "pact_widget", "灾后第 1 天立即打开小部件")
stub.items = { [2110] = { kind = "food", sub = 2 } }
fire("item_used", { item = 2110, used_up = true })
eq(L.get(0).v, "break", "灾后第 1 天破戒立即记录"); eq(stub.attrs.morale, 70, "灾后第 1 天破戒立即扣心态")

reset(); stub.day = 0; stub.hour = 8; stub.phase = "post"
reload_main()
fire("game_start", { turn = 0, reason = "new" })
require("pact.windows").on_ui({ win = "pact_sign", node = "pick_vegetarian" })
require("pact.windows").on_ui({ win = "pact_sign", node = "sign" })
eq(St.get().st, "active", "灾后第 1 天直接立约立即生效")
eq(stub.ui_open[#stub.ui_open][1], "pact_widget", "立约后立即打开小部件")
require("pact.windows").on_ui({ win = "pact_panel", open = true })
local today_val
for i = #stub.ui_set, 1, -1 do
  if stub.ui_set[i][1] == "pact_panel" and stub.ui_set[i][2] == "today" then today_val = stub.ui_set[i][3]; break end
end
eq(today_val, 1, "面板正常填充")
stub.items = { [2110] = { kind = "food", sub = 2 } }
fire("item_used", { item = 2110, used_up = true })
eq(L.get(0).v, "break"); eq(stub.attrs.morale, 70)

reset(); activate("vegetarian")
stub.day = 10; stub.hour = 13; stub.phase = "post"
L.mark(8, "break", 9); L.mark(9, "break", 9)
reload_main()
stub.items = { [2110] = { kind = "food", sub = 2 } }
fire("item_used", { item = 2110, used_up = true })
eq(L.get(10).v, "break", "三档破戒")
eq(#called("attr.add") <= 5, true, "三项一起扣，也不超过 5 次")
eq(stub.attrs.morale, 60, "心态扣够 20"); eq(stub.attrs.stamina, 60)

reset(); activate("nocook"); stub.day = 10; stub.hour = 13; stub.phase = "post"
L.mark(7, "break", 9); L.mark(8, "break", 9); L.mark(9, "break", 9)
stub.attr_rate = { morale = 0.5, stamina = 0.5, satiety = 0.5 }
reload_main()
fire("cook_done", { furniture = 50001 })
eq(L.get(10).v, "break", "不下厨三档破戒")
eq(stub.attrs.morale, 55, "倍率减半：一次事件累计最多要 50，先扣 25")

reset(); activate("nomidnight"); stub.day = 4; stub.hour = 0; stub.phase = "post"
reload_main()
stub.sleeping = false
fire("hour_start", { day = 4, hour = 0 })
eq(L.get(4).v, "break")

reset(); activate("nodefense"); stub.day = 3; stub.hour = 9; stub.phase = "post"
reload_main()
local id = require("pact.contracts").DEFENSE[1]
fire("hour_start", { day = 3, hour = 9 })
stub.handles[id] = { 5, 6 }
fire("hour_start", { day = 3, hour = 10 })
eq(L.get(3).v, "break", "多出来一件防御装置")

reset(); activate("nodefense"); stub.day = 3; stub.hour = 9; stub.phase = "post"
reload_main()
fire("furniture_built", { furniture = "other.furniture:x" })
eq(L.get(3), nil, "别的 Mod 的家具不算破戒，也不去查它")

reset(); stub.day = 0; stub.hour = 8; stub.phase = "post"
reload_main()
fire("game_start", { turn = 0, reason = "new" })
require("pact.windows").on_ui({ win = "pact_sign", node = "pick_carnivore" })
require("pact.windows").on_ui({ win = "pact_sign", node = "sign" })
stub.items = { [2101] = { kind = "food", sub = 1 } }
fire("item_used", { item = 2101, used_up = true })
eq(L.get(0).v, "break", "第 1 天(day=0)立约当天违约立即记录")
eq(stub.attrs.morale < 80, true, "第 1 天违约立即扣心态")
for h = 9, 23 do
  stub.hour = h
  fire("hour_start", { day = 0, hour = h })
end
stub.day = 1; stub.hour = 0
fire("day_start", { day = 1 })
fire("hour_start", { day = 1, hour = 0 })
stub.day = 2; stub.hour = 0
fire("day_start", { day = 2 })
fire("hour_start", { day = 2, hour = 0 })
stub.day = 3; stub.hour = 0
fire("day_start", { day = 3 })
fire("hour_start", { day = 3, hour = 0 })
eq(L.get(1).v, "keep", "第 2 天正常守约结算")
eq(L.get(2).v, "keep", "第 3 天正常守约结算且清理 wave 后不报错")

reset(); activate("nodefense"); stub.day = 3; stub.hour = 9; stub.phase = "post"
local def_id = require("pact.contracts").DEFENSE[1]
db.store.pact_state.seen = { [def_id] = 1 }
reload_main()
eq(St.seen(def_id), 1, "兼容旧存档整数 seen 键")
St.set_seen(def_id, 2)
eq(St.seen(def_id), 2, "防御家具 seen 键改为字符串写入不报错")

local diag = require("pact.diag")
local lines, real_print = {}, print
print = function(...) lines[#lines + 1] = table.concat({ ... }, "	") end
diag.on = true
diag.log("x", 1, "a")
diag.on = false
diag.log("y")
print = real_print
eq(#lines, 1, "开关关着不打印"); eq(lines[1], "[pact] x	1	a")
