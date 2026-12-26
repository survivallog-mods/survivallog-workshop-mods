local I = {}

local Id = require("heiress.id")
local C = require("heiress.calib")

function I.on_game_start()
  if not Id.is_heiress() or tag.has("heiress_init") then return end
  tag.add("heiress")
  tag.add("heiress_init")
  counter.set("heiress_fill_pass", 0)
  local a = actor.player()
  local memory = tag.has("save:heiress_finale")
  buff.add(a, "buff:heiress_fine_food")
  buff.add(a, "buff:heiress_horsemanship")
  if memory then
    buff.add(a, "buff:heiress_scarred_heart")
  else
    buff.add(a, "buff:heiress_glass_heart")
  end
  local d = C.delta("morale", attr.get(a, "morale"), attr.max(a, "morale"))
  if d ~= 0 then attr.add(a, "morale", d) end
  contact.meet("contact:heiress_mom")
  contact.meet("contact:heiress_steward")
  sms.send("sms:heiress_sms_steward_intro")
  sms.send("sms:heiress_sms_mom_intro")
  hint.show("heiress_hint_bag_sms")
  if memory then hint.show("heiress_hint_memory") end
end

function I.on_hour_start()
  if not Id.is_heiress() or not tag.has("heiress_init") or tag.has("heiress_filled") then return end
  if not tag.has("heiress_t4") then
    local a = actor.player()
    buff.add(a, "buff:heiress_family_doctor")
    tag.add("heiress_t4")
    return
  end
  counter.add("heiress_fill_pass", 1)
  if C.pass() or counter.get("heiress_fill_pass") >= C.MAX_PASSES then
    tag.add("heiress_filled")
  end
end

return I
