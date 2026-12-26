local M = {}

local Id = require("heiress.id")
local Init = require("heiress.init")
local Bag = require("heiress.bag")
local S = require("heiress.sync")
local A = require("heiress.actions")
local D = require("heiress.diag")

event.on("game_start", function(e)
  D.log("game_start", e.turn, e.reason)
  Init.on_game_start()
end)

event.on("hour_start", function()
  S.sync()
  Init.on_hour_start()
  Bag.on_hour_start()
end)

event.on("container_open", function(e) Bag.on_container_open(e) end)
event.on("action_done", function(e) Bag.on_action_done(e) end)

event.on("riot_start", function()
  if not Id.is_heiress() or not tag.has("heiress") then return end
  talk.say("heiress_talk_riot")
end)

event.on("plant_harvest", function(e) A.on_harvest(e) end)
event.on("craft_done", function(e) A.on_craft(e) end)
event.on("story_fire", function(e) A.on_story_fire(e) end)
event.on("trade_done", function(e) S.on_trade(e) end)

event.on("timer", function(e)
  if e.tag == "heiress_sync" then
    S.sync()
  elseif e.tag == "heiress_bag_open" then
    Bag.on_timer(e)
  end
end)

time.after(1, "heiress_sync")

return M
