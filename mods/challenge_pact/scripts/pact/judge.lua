local J = {}

local C = require("pact.contracts")
local MEAT_DISHES = require("pact.meat_dishes")

local DEFENSE = {}
for _, id in ipairs(C.DEFENSE) do
  DEFENSE[id] = true
end

local TEXT_KEY = {
  vegetarian = "brk_eat",
  nosnack = "brk_eat",
  carnivore = "brk_eat",
  teetotal = "brk_drink",
  nomed = "brk_med",
  nocraft = "brk_craft",
  nocook = "brk_cook",
  nogarden = "brk_plant",
  nodefense = "brk_build",
  stayhome = "brk_explore",
  earlybird = "brk_night",
  selfsufficient = "brk_trade",
  nomidnight = "brk_awake",
  goout = "brk_no_out",
  boozer = "brk_no_drink",
}

function J.own(ref)
  return type(ref) == "string" and ref:sub(1, 10) == "item:pact_"
end

function J.item_verdict(key, ref, info)
  if not info or J.own(ref) then return nil end
  local food = info.kind == "food"
  if key == "vegetarian" then
    if food and (C.MEAT[info.sub] or MEAT_DISHES[ref]) then return "banned" end
  elseif key == "carnivore" then
    if food and not C.MEAT[info.sub] then return "banned" end
  elseif key == "teetotal" then
    if food and info.sub == 10 then return "banned" end
  elseif key == "nosnack" then
    if food and (info.sub == 7 or info.sub == 9) then return "banned" end
  elseif key == "boozer" then
    if food and info.sub == 10 then return "met" end
  elseif key == "nomed" then
    if info.kind == "medicine" then return "banned" end
  end
  return nil
end

function J.craft_verdict(key)
  if key == "nocraft" then return "banned" end
  return nil
end

function J.cook_verdict(key, furniture_id)
  if key == "nocook" and not C.DRINK_STATION[furniture_id] then return "banned" end
  return nil
end

function J.plant_verdict(key)
  if key == "nogarden" then return "banned" end
  return nil
end

function J.build_verdict(key, furniture_id)
  if key == "nodefense" and DEFENSE[furniture_id] then return "banned" end
  return nil
end

function J.explore_verdict(key, hour)
  if key == "stayhome" then return "banned" end
  if key == "earlybird" and hour >= 19 then return "banned" end
  if key == "goout" then return "met" end
  return nil
end

function J.trade_verdict(key, event_name)
  if key == "selfsufficient" and event_name ~= nil then return "banned" end
  return nil
end

function J.midnight_verdict(key, sleeping, wave_fighting)
  if key == "nomidnight" and not sleeping and not wave_fighting then return "banned" end
  return nil
end

function J.at_eod(key, fulfilled, waived)
  if fulfilled then return "keep" end
  if waived then return "pass" end
  return "break"
end

function J.text_key(key, event_name)
  return TEXT_KEY[key]
end

return J
