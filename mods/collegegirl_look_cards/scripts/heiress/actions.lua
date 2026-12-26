local A = {}

local Id = require("heiress.id")

A.DIY_CRAFTS = 2
A.RAIN_TOUGH_CAP = 2

function A.on_harvest(e)
  if not Id.is_heiress() or e.by ~= "player" then return end
  if not tag.has("heiress_first_harvest") then tag.add("heiress_first_harvest") end
  if tag.has("heiress_diy_open") and not tag.has("heiress_diy_h1") then
    tag.add("heiress_diy_h1")
    hint.show("heiress_hint_diy_h")
  end
end

function A.on_craft(e)
  if not Id.is_heiress() or not tag.has("heiress_diy_open") or tag.has("heiress_diy_c2") or not e.success then return end
  if counter.add("heiress_crafts", 1) >= A.DIY_CRAFTS then
    tag.add("heiress_diy_c2")
    hint.show("heiress_hint_diy_c")
  end
end

function A.on_story_fire(e)
  if not Id.is_heiress() or e.event ~= "event:heiress_diy" then return end
  tag.add("heiress_diy_open")
end

function A.on_result(e)
  if not Id.is_heiress() or not e or e.event ~= "heiress_rain_endure" then return end
  if counter.get("heiress_rain_tough") < A.RAIN_TOUGH_CAP then
    counter.add("heiress_rain_tough", 1)
    counter.add("tough", 1)
  end
end

return A
