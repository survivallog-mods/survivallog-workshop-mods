local I = {}

I.CARD = "card:evening_dress"

function I.is_heiress()
  return player.protagonist() == I.CARD
end

return I
