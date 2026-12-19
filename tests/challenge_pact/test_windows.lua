local W = require("pact.windows")
local St = require("pact.state")
local function last_set(win, path)
  for i = #stub.ui_set, 1, -1 do
    if stub.ui_set[i][1] == win and stub.ui_set[i][2] == path then return stub.ui_set[i][3] end
  end
end

reset(); stub.day = 10; stub.hour = 9
activate("vegetarian")
require("pact.ledger").mark(2, "keep", 0); require("pact.ledger").mark(3, "keep", 0)
W.on_ui({ win = "pact_panel", open = true })
eq(last_set("pact_panel", "ck"), 1, "第一条契约")
eq(last_set("pact_panel", "st"), 2, "生效中")
eq(last_set("pact_panel", "tier"), 1); eq(last_set("pact_panel", "keep"), 2)
eq(last_set("pact_panel", "today"), 1, "今天守约中"); eq(last_set("pact_panel", "qr"), 1, "素食主义者有速查表")

reset(); stub.day = 0; stub.hour = 3
W.on_ui({ win = "pact_sign", open = true })
eq(last_set("pact_sign", "pick"), 3)
eq(last_set("pact_sign", "diff"), 1)
eq(last_set("pact_sign", "defer"), 0)
W.on_ui({ win = "pact_sign", node = "pick_goout" })
eq(last_set("pact_sign", "pick"), 10)
eq(last_set("pact_sign", "diff"), 2)
eq(last_set("pact_sign", "defer"), 1)
W.on_ui({ win = "pact_sign", node = "pick_carnivore" })
eq(last_set("pact_sign", "pick"), 5)
eq(last_set("pact_sign", "diff"), 3)
eq(last_set("pact_sign", "defer"), 0)
W.on_ui({ win = "pact_sign", node = "sign" })
eq(St.get().contract, "carnivore"); eq(stub.ui_closed[#stub.ui_closed], "pact_sign")

reset()
W.on_ui({ win = "pact_sign", open = true }); W.on_ui({ win = "pact_sign", node = "later" })
eq(St.take_open(), false)

reset(); stub.day = 0; stub.hour = 3; stub.phase = "pre"
require("pact.state").sign("teetotal")
W.on_ui({ win = "pact_panel", open = true })
eq(last_set("pact_panel", "ck"), 3, "窗口期先显示戒酒")
eq(last_set("pact_panel", "st"), 1, "窗口期状态")
W.on_ui({ win = "pact_panel", node = "swap" })
W.on_ui({ win = "pact_sign", node = "pick_vegetarian" })
W.on_ui({ win = "pact_sign", node = "sign" })
eq(last_set("pact_panel", "ck"), 1, "换一条关闭子窗后立即刷新契约面板")

reset(); stub.day = 20; stub.hour = 5
activate("vegetarian")
W.on_ui({ win = "pact_panel", open = true }); W.on_ui({ win = "pact_panel", node = "void" })
eq(St.get().st, "active", "没确认之前不动")
eq(stub.ui_open[#stub.ui_open][1], "pact_void_confirm")
W.on_ui({ win = "pact_void_confirm", node = "void_no" })
eq(St.get().st, "active")
W.on_ui({ win = "pact_panel", node = "void" }); W.on_ui({ win = "pact_void_confirm", node = "void_yes" })
eq(St.get().st, "voided")
eq(stub.ui_closed[#stub.ui_closed], "pact_widget", "毁约后关闭小部件")

reset(); stub.day = 20; stub.hour = 5; stub.phase = "post"
W.on_ui({ win = "pact_panel", open = true })
eq(last_set("pact_panel", "can_sign"), 0, "过了开局，没有立约入口")

reset(); stub.day = 0; stub.hour = 5; stub.phase = "pre"
W.on_ui({ win = "pact_panel", open = true })
eq(last_set("pact_panel", "can_sign"), 1, "灾前有立约入口")

reset(); stub.day = 1; stub.hour = 5; stub.phase = "post"
W.on_ui({ win = "pact_panel", open = true })
eq(last_set("pact_panel", "can_sign"), 1, "没有灾前阶段的档，灾后第 1 天还有")

reset(); stub.day = 12; stub.hour = 9
activate("vegetarian")
for d = 0, 11 do St.push_log("keep", d, 1) end
W.on_ui({ win = "pact_panel", open = true })
eq(#last_set("pact_panel", "log"), 10, "日志列表只写前 10 行")
eq(last_set("pact_panel", "log_cnt"), 10, "日志条数同步")
eq(last_set("pact_panel", "log")[1].day, 12, "最新的一条在最上面且按 1 起算")

reset(); stub.day = 0; stub.hour = 12; stub.phase = "post"
activate("carnivore")
stub.names[2110] = "烤肉"
St.push_log("break", 0, 1, 2110)
St.push_log("break", 1, 2, 9999)
W.on_ui({ win = "pact_panel", open = true })
local lrows = last_set("pact_panel", "log")
eq(last_set("pact_panel", "log_cnt"), 2)
eq(lrows[1].day, 2); eq(lrows[1].has_item, 1); eq(lrows[1].item_name, "9999", "取不到物品名时回退编号")
eq(lrows[2].day, 1, "第 0 天日志显示为第 1 天"); eq(lrows[2].has_item, 1); eq(lrows[2].item_name, "烤肉")

reset(); stub.day = 5; stub.hour = 5
activate("vegetarian")
stub.items = { [2110] = { kind = "food", sub = 2 } }; stub.bag = { { item = 2110, count = 2 } }
W.on_ui({ win = "pact_panel", open = true })
deep(last_set("pact_panel", "banned"), { { item = 2110, count = 2, has2 = 0 } })
eq(last_set("pact_panel", "cnt_b"), 1); eq(last_set("pact_panel", "cnt_a"), 0)

reset(); stub.day = 5; stub.hour = 5
activate("vegetarian")
stub.items = {
  [2110] = { kind = "food", sub = 2 },
  [2111] = { kind = "food", sub = 2 },
  [2112] = { kind = "food", sub = 2 },
  [2501] = { kind = "food", sub = 1 },
  [2502] = { kind = "food", sub = 1 },
}
stub.bag = {
  { item = 2110, count = 1 }, { item = 2111, count = 2 }, { item = 2112, count = 3 },
  { item = 2501, count = 4 }, { item = 2502, count = 5 },
}
W.on_ui({ win = "pact_panel", open = true })
deep(last_set("pact_panel", "banned"), {
  { item = 2110, count = 1, has2 = 1, item2 = 2111, count2 = 2 },
  { item = 2112, count = 3, has2 = 0 },
}, "每行打两件")
deep(last_set("pact_panel", "allowed"), {
  { item = 2501, count = 4, has2 = 1, item2 = 2502, count2 = 5 },
})
eq(last_set("pact_panel", "cnt_b"), 3); eq(last_set("pact_panel", "cnt_a"), 2)

reset(); stub.day = 5; stub.hour = 5
activate("boozer")
stub.items = { [2158] = { kind = "food", sub = 10 }, [2502] = { kind = "food", sub = 1 } }
stub.bag = { { item = 2158, count = 2 }, { item = 2502, count = 1 } }
W.on_ui({ win = "pact_panel", open = true })
eq(last_set("pact_panel", "list_mode"), 1, "列表显示")
eq(last_set("pact_panel", "drink_mode"), 1, "今天该喝的")
eq(last_set("pact_panel", "ban_mode"), 0)
deep(last_set("pact_panel", "banned"), { { item = 2158, count = 2, has2 = 0 } }, "嗜酒如命借用同一栏列酒")
deep(last_set("pact_panel", "allowed"), {}, "嗜酒如命没有能吃一栏")
eq(last_set("pact_panel", "cnt_b"), 1)
