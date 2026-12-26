local P = {}

P.BAG_ITEMS = {
  { "item:heiress_champagne", 5 },
  { "item:heiress_pearls", 1 },
  { "item:heiress_blackcard", 1 },
}

function P.give_bag()
  local total = 0
  for _, entry in ipairs(P.BAG_ITEMS) do
    local got = inv.add(entry[1], entry[2], { drop = true })
    total = total + (got or 0)
  end
  return total
end

return P
