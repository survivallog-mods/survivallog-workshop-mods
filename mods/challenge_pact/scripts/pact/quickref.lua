local Q = {}

local C = require("pact.contracts")
local J = require("pact.judge")
local L = require("pact.ledger")

local ROWS = 30
local HAS_TABLE = { vegetarian = true, boozer = true, teetotal = true, nosnack = true, carnivore = true, nomed = true }

local function add(counts, ref, n)
  local info = item.info(ref)
  if not info or (info.kind ~= "food" and info.kind ~= "medicine") then return end
  counts[ref] = (counts[ref] or 0) + n
end

local function collect()
  local counts = {}
  for _, it in ipairs(inv.list()) do
    add(counts, it.item, it.count)
  end
  pcall(function()
    for _, id in ipairs(C.HOME_STORAGE) do
      for _, h in ipairs(furniture.list(id)) do
        for _, it in ipairs(furniture.items(h)) do
          add(counts, it.item, it.count)
        end
      end
    end
  end)
  return counts
end

local function earlier(a, b)
  local a_number, b_number = type(a) == "number", type(b) == "number"
  if a_number and b_number then return a < b end
  if a_number then return true end
  if b_number then return false end
  return a < b
end

local function row(ref, n)
  return { item = ref, count = n }
end

function Q.build(key)
  if not HAS_TABLE[key] then return nil end
  local counts = collect()
  local refs = {}
  for ref in pairs(counts) do
    refs[#refs + 1] = ref
  end
  table.sort(refs, earlier)
  if key == "boozer" then
    local out = { todo = {}, more_todo = 0, done = L.met(time.day()) ~= nil }
    for _, ref in ipairs(refs) do
      if J.item_verdict(key, ref, item.info(ref)) == "met" then
        if #out.todo < ROWS then
          out.todo[#out.todo + 1] = row(ref, counts[ref])
        else
          out.more_todo = out.more_todo + 1
        end
      end
    end
    return out
  end
  local out = { banned = {}, allowed = {}, more_banned = 0, more_allowed = 0 }
  for _, ref in ipairs(refs) do
    local name = J.item_verdict(key, ref, item.info(ref)) == "banned" and "banned" or "allowed"
    local list = out[name]
    if #list < ROWS then
      list[#list + 1] = row(ref, counts[ref])
    else
      out["more_" .. name] = out["more_" .. name] + 1
    end
  end
  return out
end

return Q
