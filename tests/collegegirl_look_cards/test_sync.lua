local S = require("heiress.sync")
local CARD = "card:evening_dress"

local function plugged()
  reset(); stub.protagonist = CARD
  event.on("hour_start", function() S.sync() end)
  event.on("trade_done", function(e) S.on_trade(e) end)
end

plugged()
fire("hour_start", {})
eq(tag.has("heiress_neighbor_gone"), false, "官方标签没有就不加")
tag.add("official:TAG_COMPANION_MAN_DEAD"); tag.add("official:COMPANION_AFFINITY_LV3")
reset_writes()
fire("hour_start", {})
eq(tag.has("heiress_neighbor_gone"), true); eq(tag.has("heiress_neighbor_close"), true, "三级也算")
eq(#called("tag.add"), 2)
fire("hour_start", {})
eq(#called("tag.add"), 2, "已有的不重复加")

plugged()
fire("trade_done", { kind = "stranger", items_out = { { item = 2115, count = 2 }, { item = "item:heiress_pearls", count = 1 } } })
eq(tag.has("heiress_pearls_traded"), true, "项链被拿去交易")
plugged()
fire("trade_done", { kind = "stranger", items_out = { { item = "item:heiress_blackcard", count = 1 } } })
eq(tag.has("heiress_pearls_traded"), false, "别的物品不算")

reset()
event.on("hour_start", function() S.sync() end)
tag.add("official:TAG_COMPANION_MAN_DEAD")
reset_writes()
fire("hour_start", {})
eq(#called("tag.add"), 0, "不是这张卡不同步")

reset()
event.on("trade_done", function(e) S.on_trade(e) end)
fire("trade_done", { kind = "stranger", items_out = { { item = "item:heiress_pearls", count = 1 } } })
eq(tag.has("heiress_pearls_traded"), false, "不是这张卡：项链交易不记")
