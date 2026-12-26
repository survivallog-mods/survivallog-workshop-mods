local F = {}

local Id = require("heiress.id")

F.THRESHOLD = 5
F.NET_THRESHOLD = 4
F.ESCAPE_HEAVY = 3

function F.on_result(e)
  if not Id.is_heiress() then return end
  local a = actor.player()
  local tough = counter.get("tough")
  local esc = counter.get("escape")
  buff.remove(a, "buff:heiress_glass_heart")
  if tough >= F.THRESHOLD and (tough - esc) >= F.NET_THRESHOLD then
    buff.remove(a, "buff:heiress_scarred_heart")
    buff.add(a, "buff:heiress_grown_heart")
    hint.show("heiress_hint_grown")
  else
    if not buff.has(a, "buff:heiress_scarred_heart") then buff.add(a, "buff:heiress_scarred_heart") end
    hint.show(esc >= F.ESCAPE_HEAVY and "heiress_hint_scarred_escape" or "heiress_hint_scarred")
  end
  tag.add("heiress_finale_done")
  tag.add("save:heiress_finale")
end

return F
