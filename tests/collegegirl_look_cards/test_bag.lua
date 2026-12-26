local Bag = require("heiress.bag")
local CARD = "card:evening_dress"

local function setup(card)
  reset()
  if card ~= false then
    stub.protagonist = CARD
    tag.add("heiress")
  end
  event.on("container_open", function(e) Bag.on_container_open(e) end)
  event.on("action_done", function(e) Bag.on_action_done(e) end)
  event.on("timer", function(e) Bag.on_timer(e) end)
  event.on("hour_start", function() Bag.on_hour_start() end)
  event.on("setting_change", function(e) Bag.on_ui(e) end)
end

-- 0. 金额千分位格式化
eq(Bag.format_cash(100), "100")
eq(Bag.format_cash(2000), "2,000")
eq(Bag.format_cash(200000), "200,000")

-- 1. 默认档位为 2000，且完整流程：家里开柜说话 -> 关柜弹窗带格式化金额 -> 点领取发钱发物
setup()
eq(Bag.cash_amount(), 2000, "默认现金档位 2000")
fire("container_open", { explore = true, first_time = true })
eq(tag.has("heiress_bag_spotted"), false, "探索地图开柜不触发")
fire("action_done", { kind = "furniture" })
eq(#stub.ui_open, 0, "探索地图不弹手包窗")

fire("container_open", { explore = false, first_time = true })
eq(tag.has("heiress_bag_spotted"), true, "家里开柜打标记")
eq(stub.hints[1][1], "heiress_talk_bag_found", "家里开柜冒泡台词")
fire("action_done", { kind = "furniture", completed = false })
eq(#stub.ui_open, 1, "关柜弹出手包确认窗")
eq(stub.ui_open[1][1], "heiress_bag")
deep(stub.ui_open[1][2], { cash = "2,000" }, "开窗传入格式化金额")

-- 从 ESC->Mod 打开时 e.open 刷新金额
reset_writes()
stub.settings.opening_cash = 5
fire("setting_change", { win = "heiress_bag", open = true })
eq(#stub.ui_set, 1, "e.open 刷新窗口金额")
deep(stub.ui_set[1], { "heiress_bag", "cash", "5,000" })
stub.settings.opening_cash = nil

reset_writes()
fire("setting_change", { win = "heiress_bag", node = "claim" })
eq(stub.money, 2000, "确认后发出默认 2000 现金")
eq(#called("money.give"), 1)
eq(inv.count("item:heiress_champagne"), 5, "香槟 5 瓶")
eq(inv.count("item:heiress_pearls"), 1, "珍珠项链")
eq(inv.count("item:heiress_blackcard"), 1, "黑卡")
eq(tag.has("heiress_bag_claimed"), true, "打上已领取标签")
eq(stub.sounds[1], "official:coin", "播放金币音效")
eq(stub.hints[1][1], "heiress_hint_bag_claimed"); eq(stub.hints[1][2], "2,000")
eq(stub.ui_closed[1], "heiress_bag", "领完关窗")

-- 重复点击领取拦截
reset_writes()
fire("setting_change", { win = "heiress_bag", node = "claim" })
eq(stub.money, 2000, "不能重复领钱")
eq(#called("inv.add"), 0, "不能重复领物品")
eq(stub.ui_closed[1], "heiress_bag")

-- 2. 切到最高档 200,000（第 10 档）拆两次 100,000 发出
setup()
stub.settings.opening_cash = 10
eq(Bag.cash_amount(), 200000, "第 10 档为 200,000")
fire("setting_change", { win = "heiress_bag", node = "claim" })
eq(stub.money, 200000, "200,000 完整到账")
eq(#called("money.give"), 2, "超过 100,000 拆两次发")
eq(called("money.give")[1][1], 100000)
eq(called("money.give")[2][1], 100000)
eq(stub.money_left, 0)
eq(stub.hints[1][2], "200,000")

-- 3. 切到最低档 100（第 1 档）
setup()
stub.settings.opening_cash = 1
eq(Bag.cash_amount(), 100, "第 1 档为 100")
fire("setting_change", { win = "heiress_bag", node = "claim" })
eq(stub.money, 100)

-- 4. 关柜被阻塞时定时重试弹出
setup()
stub.ui_block = true
fire("container_open", { explore = false })
fire("action_done", { kind = "furniture" })
eq(#stub.ui_open, 0, "阻塞时未打开")
eq(called("time.after")[1][2], "heiress_bag_open", "排一个重试定时器")
stub.ui_block = false
fire("timer", { tag = "heiress_bag_open" })
eq(#stub.ui_open, 1, "定时器重试成功打开")
eq(stub.ui_open[1][1], "heiress_bag")
deep(stub.ui_open[1][2], { cash = "2,000" })

-- 5. 点放回柜子：不发钱发物，给出提示并关窗
setup()
fire("setting_change", { win = "heiress_bag", node = "later" })
eq(stub.money, 0); eq(#called("inv.add"), 0)
eq(tag.has("heiress_bag_claimed"), false)
eq(stub.hints[1][1], "heiress_hint_bag_later")
eq(stub.ui_closed[1], "heiress_bag")

-- 6. 悠闲时光 / 额度不足时：不发物也不打已领取标签
setup()
stub.money_left = 0
fire("setting_change", { win = "heiress_bag", node = "claim" })
eq(stub.money, 0); eq(#called("inv.add"), 0)
eq(tag.has("heiress_bag_claimed"), false, "给钱失败时不标记已领取")
eq(stub.hints[1][1], "heiress_hint_bag_blocked")

-- 7. 非本卡主角：开柜和按钮全无效
setup(false)
fire("container_open", { explore = false })
fire("action_done", { kind = "furniture" })
eq(#stub.ui_open, 0, "非本卡不弹窗")
fire("setting_change", { win = "heiress_bag", node = "claim" })
eq(stub.money, 0); eq(#called("inv.add"), 0)
