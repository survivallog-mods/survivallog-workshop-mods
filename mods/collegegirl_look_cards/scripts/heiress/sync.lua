local S = {}

local Id = require("heiress.id")

function S.sync()
  if not Id.is_heiress() then return end
  if tag.has("official:TAG_COMPANION_MAN_DEAD") and not tag.has("heiress_neighbor_gone") then
    tag.add("heiress_neighbor_gone")
  end
  local close = tag.has("official:COMPANION_AFFINITY_LV2") or tag.has("official:COMPANION_AFFINITY_LV3")
  if close and not tag.has("heiress_neighbor_close") then
    tag.add("heiress_neighbor_close")
  end
end

function S.on_trade(e)
  if not Id.is_heiress() then return end
  for _, entry in ipairs(e.items_out) do
    if entry.item == "item:heiress_pearls" then tag.add("heiress_pearls_traded") end
  end
end

return S
