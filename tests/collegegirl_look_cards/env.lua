local sandbox_reset, sandbox_fire = reset, fire
local in_event = false
local ops = {}

local function tick(name, limit, msg)
  if not in_event then return end
  ops[name] = (ops[name] or 0) + 1
  if ops[name] > limit then error(msg, 3) end
end

local function rec(name, ...)
  local list = calls[name] or {}
  calls[name] = list
  list[#list + 1] = { ... }
end

local function declared(block, kind, ref)
  if not DATA.get(block, ref) then error(kind .. ": not declared: " .. ref, 3) end
  return ref:match("^%a+:(.+)$")
end

function reset()
  sandbox_reset()
  stub.protagonist, stub.met, stub.sms = "workingboy", {}, {}
  stub.money, stub.money_left = 0, 200000
  stub.settings, stub.sounds, stub.ui_block = {}, {}, false
end

function fire(name, e)
  ops = {}
  in_event = true
  local ok, err = pcall(sandbox_fire, name, e)
  in_event = false
  if not ok then error(err, 0) end
end

player.protagonist = function() return stub.protagonist end
player.money = function() return stub.money end
reset()

local sandbox_inv_add = inv.add
inv.add = function(item, n, options)
  tick("inv", 20, "inv limit 20")
  if options and options.drop then
    tick("inv_drop", 5, "inv drop limit 5")
    if in_event and n > 20 then error("inv drop max 20", 3) end
  end
  return sandbox_inv_add(item, n, options)
end

local sandbox_tag_add, sandbox_tag_remove = tag.add, tag.remove
tag.add = function(name)
  tick("tag", 8, "tag limit 8")
  rec("tag.add", name)
  return sandbox_tag_add(name)
end

tag.remove = function(name)
  tick("tag", 8, "tag limit 8")
  rec("tag.remove", name)
  return sandbox_tag_remove(name)
end

local sandbox_counter_add, sandbox_counter_set = counter.add, counter.set
counter.add = function(name, n)
  tick("counter", 8, "counter limit 8")
  return sandbox_counter_add(name, n)
end

counter.set = function(name, v)
  tick("counter", 8, "counter limit 8")
  return sandbox_counter_set(name, v)
end

local sandbox_talk_say = talk.say
talk.say = function(key, ...)
  tick("talk", 2, "talk limit 2")
  return sandbox_talk_say(key, ...)
end

local sandbox_ui_open = ui.open
ui.open = function(win, data)
  if stub.ui_block then
    rec("ui.open_blocked", win)
    return nil, "blocked"
  end
  return sandbox_ui_open(win, data)
end

sound = {
  play = function(key, volume)
    tick("sound", 4, "sound limit 4")
    rec("sound.play", key, volume)
    stub.sounds[#stub.sounds + 1] = key
    return true
  end,
}

setting = {
  get = function(key)
    local entry = DATA.get("settings", "setting:" .. key)
    if not entry then error("setting: not declared: " .. tostring(key), 3) end
    if stub.settings[key] ~= nil then return stub.settings[key] end
    return entry.default
  end,
}

money = {
  give_left = function()
    return stub.money_left
  end,
  give = function(n)
    tick("money", 4, "money limit 4")
    if type(n) ~= "number" or n ~= math.floor(n) or n < 1 or n > 100000 then
      error("money.give: n out of range: " .. tostring(n), 3)
    end
    rec("money.give", n)
    if not stub.money_left or stub.money_left < n then return nil, "blocked" end
    stub.money_left = stub.money_left - n
    stub.money = stub.money + n
    return true
  end,
  pay = function(n)
    tick("money", 4, "money limit 4")
    if type(n) ~= "number" or n ~= math.floor(n) or n < 1 or n > 100000 then
      error("money.pay: n out of range: " .. tostring(n), 3)
    end
    rec("money.pay", n)
    if stub.money < n then return nil, "not_enough" end
    stub.money = stub.money - n
    return true
  end,
}

contact = {
  meet = function(ref)
    local key = declared("contacts", "contact", ref)
    tick("contact", 3, "contact limit 3")
    rec("contact.meet", ref)
    stub.met[key] = true
    return true
  end,
}

sms = {
  send = function(ref)
    local key = declared("messages", "sms", ref)
    tick("sms", 3, "sms limit 3")
    rec("sms.send", ref)
    stub.sms[key] = true
    return true
  end,
}
