local T = require("pact.tables")
for tier = 1, 5 do
  for diff = 1, 4 do
    local it = DATA.get("items", T.tonic_key(tier, diff))
    eq(it ~= nil, true, "缺 " .. T.tonic_key(tier, diff))
    deep(it.food, T.potion(tier, diff), "补剂 " .. tier .. "/" .. diff)
    eq(it.useTimes, 1); eq(it.shelfLifeDays, 5); eq(it.appearanceOf, 2413)
    eq(type(it.name.zh), "string"); eq(type(it.name.en), "string")
    eq(type(it.desc.zh), "string"); eq(type(it.desc.en), "string")
  end
end
local r = DATA.get("items", "item:pact_ration")
deep(r.food, { satiety = 30, morale = 5 }); eq(r.subCategory, 1); eq(r.shelfLifeDays, 60)
deep(DATA.get("items", "item:pact_tea").addBuffs, { "buff:pact_tea_buff" })
deep(DATA.get("items", "item:pact_medal").addBuffs, { "buff:pact_medal_buff" })
eq(DATA.get("recipes", "recipe:pact_ration_recipe").locked, true)
