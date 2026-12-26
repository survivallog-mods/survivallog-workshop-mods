local Id = require("heiress.id")
local P = require("heiress.pack")
local CARD = "card:evening_dress"

eq(Id.is_heiress(), false, "默认主角不是这张卡")
stub.protagonist = CARD
eq(Id.is_heiress(), true, "是这张卡")

reset(); stub.protagonist = CARD
local n
event.on("hour_start", function() n = P.give_bag() end)
fire("hour_start", {})
local add = called("inv.add")
eq(n, 7, "手包共 7 件专属物品"); eq(#add, 3, "只调 3 次 inv.add")
for i = 1, 3 do eq(add[i][3].drop, true, "都带 drop") end
deep({ add[1][1], add[1][2] }, { "item:heiress_champagne", 5 }, "香槟 5 瓶")
deep({ add[2][1], add[2][2] }, { "item:heiress_pearls", 1 }, "项链")
deep({ add[3][1], add[3][2] }, { "item:heiress_blackcard", 1 }, "黑卡")

reset(); stub.protagonist = CARD; stub.bag_space = 0
event.on("hour_start", function() P.give_bag() end)
fire("hour_start", {})
eq(#stub.ground, 7, "背包满时 7 件全掉在脚边，一件不丢")
eq(#stub.bag, 0, "背包里没放进去")
