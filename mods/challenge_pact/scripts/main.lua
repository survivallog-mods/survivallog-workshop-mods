local M = {}

local J = require("pact.judge")
local L = require("pact.ledger")
local St = require("pact.state")
local S = require("pact.settlement")
local W = require("pact.windows")
local Widget = require("pact.widget")
local diag = require("pact.diag")

local want_open, tries = false, 0

local function active_key()
  if St.is_active() then return St.get().contract end
  return nil
end

local function pact_key()
  local s = St.get()
  if s and (s.st == "window" or s.st == "active") then return s.contract end
  return nil
end

local function breach(key, text_key, item_ref)
  S.on_violation(key, time.day(), time.hour(), text_key, item_ref)
end

local function ban(check)
  local key = active_key()
  if key and check(key) == "banned" then
    breach(key, J.text_key(key))
  end
end

local function try_open()
  if not want_open and St.take_open() then
    want_open, tries = true, 0
  end
  if not want_open then return end
  tries = tries + 1
  local ok, code = W.open_sign()
  diag.log("ui.open", ok, code)
  if ok or tries >= 12 then
    want_open = false
  end
end

local function flush()
  local was_active = St.is_active()
  try_open()
  S.reconcile(time.day(), time.hour())
  if St.is_active() then
    if not was_active then Widget.open() end
    Widget.refresh()
  end
end

local function wave_state()
  local w = wave.get()
  return w and w.state or nil
end

local function wave_fighting()
  return wave_state() == "fighting" or wave_state() == "charge"
end

event.on("game_start", function(e)
  diag.log("game_start", e.turn, e.reason)
  St.reset_round()
  L.reset()
  counter.set("pact_settled_day", 0)
  St.request_open()
end)

event.on("day_start", function(e)
  diag.log("day_start", e.day)
  S.begin_event()
  if St.is_active() then Widget.open() end
  flush()
end)

event.on("hour_start", function(e)
  S.begin_event()
  diag.log("hour_start", e.day, e.hour, e.skipped)
  diag.log("wave", wave_state())
  if St.is_active() then
    S.poll_defense(e.day)
    L.wave_sample(e.day, wave_fighting(), e.skipped or 0)
  end
  flush()
end)

event.on("map_change", function()
  S.begin_event()
  flush()
  if St.is_active() then Widget.open() end
end)

event.on("timer", function(e)
  if e.tag ~= "pact_flush" then return end
  S.begin_event()
  flush()
end)

event.on("item_used", function(e)
  S.begin_event()
  local info = item.info(e.item)
  diag.log("item_used", e.item, info and info.kind, info and info.sub)
  local key = pact_key()
  if key then
    local verdict = J.item_verdict(key, e.item, info)
    if verdict == "banned" then
      breach(key, J.text_key(key), e.item)
    elseif verdict == "met" then
      S.on_met(key, time.day(), time.hour())
    end
  end
  flush()
end)

event.on("pet_interact", function(e)
  diag.log("pet_interact", e.kind, e.item)
end)

event.on("craft_done", function(e)
  S.begin_event()
  diag.log("craft_done", e.recipe)
  ban(J.craft_verdict)
  flush()
end)

event.on("cook_done", function(e)
  S.begin_event()
  diag.log("cook_done", e.furniture)
  ban(function(key) return J.cook_verdict(key, e.furniture) end)
  flush()
end)

local function on_plant(name, e)
  S.begin_event()
  diag.log(name, e.by)
  ban(J.plant_verdict)
  flush()
end
event.on("plant_sow", function(e) on_plant("plant_sow", e) end)
event.on("plant_harvest", function(e) on_plant("plant_harvest", e) end)

event.on("furniture_built", function(e)
  S.begin_event()
  diag.log("furniture_built", e.furniture)
  local key = active_key()
  if key then
    S.note_built(e.furniture)
    if J.build_verdict(key, e.furniture) == "banned" then breach(key, J.text_key(key)) end
  end
  flush()
end)

event.on("explore_start", function()
  S.begin_event()
  local key = pact_key()
  if key then
    local verdict = J.explore_verdict(key, time.hour())
    if verdict == "banned" then
      breach(key, J.text_key(key))
    elseif verdict == "met" then
      S.on_met(key, time.day(), time.hour())
    end
  end
  flush()
end)

local function on_trade(e)
  S.begin_event()
  diag.log("trade_done", e.kind)
  ban(function(key) return J.trade_verdict(key, "trade_done") end)
  flush()
end
event.on("trade_done", on_trade)
event.on("order_done", on_trade)
event.on("neighbor_gift", on_trade)

local today, hour, minute = time.day(), time.hour(), time.minute()
St.detect_round(today, hour, minute, time.phase())
St.migrate()
St.on_day_start(today, time.phase())
L.truncate(today, hour, minute)
St.rollback(today, hour, minute)
if St.is_active() then
  Widget.open()
  if hour == 0 then L.wave_sample(today, wave_fighting(), 0) end
end
time.after(10, "pact_flush")

return M
