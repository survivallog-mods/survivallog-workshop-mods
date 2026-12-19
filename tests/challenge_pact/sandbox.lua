local lua_load = load
local READ, MOD, FIX = readfile, mod_scripts, fixture_scripts
readfile, mod_scripts, fixture_scripts = nil, nil, nil

assertions = 0


local function show(v)
  if type(v) ~= "table" then return tostring(v) end
  local parts = {}
  for k, x in pairs(v) do parts[#parts + 1] = tostring(k) .. "=" .. show(x) end
  table.sort(parts)
  return "{" .. table.concat(parts, ",") .. "}"
end

local function fail(msg, a, b)
  error((msg or "断言失败") .. "：期望 " .. show(b) .. "，实际 " .. show(a), 3)
end

function eq(a, b, msg)
  assertions = assertions + 1
  if a ~= b then fail(msg, a, b) end
end

local function same(a, b)
  if a == b then return true end
  if type(a) ~= "table" or type(b) ~= "table" then return false end
  for k, v in pairs(a) do
    if not same(v, b[k]) then return false end
  end
  for k in pairs(b) do
    if a[k] == nil then return false end
  end
  return true
end

function deep(a, b, msg)
  assertions = assertions + 1
  if not same(a, b) then fail(msg, a, b) end
end

local function copy(v)
  if type(v) ~= "table" then return v end
  local t = {}
  for k, x in pairs(v) do t[k] = copy(x) end
  return t
end


stub, calls, handlers = {}, {}, {}
db = { store = {}, profile = {}, counter = {}, tag = {} }
local buff_ops, attr_ops, attr_sum, hint_ops, in_event = 0, 0, {}, 0, false
local cache = {}

local function wipe(t)
  for k in pairs(t) do t[k] = nil end
end

local function fresh()
  stub.attrs = { satiety = 80, morale = 80, stamina = 80, vitality = 80 }
  stub.caps = { satiety = 100, morale = 100, stamina = 100, vitality = 100 }
  stub.day, stub.hour, stub.min, stub.phase = 0, 0, 0, "pre"
  stub.sleeping, stub.wave = false, nil
  stub.bag, stub.bag_space, stub.ground = {}, 99, {}
  stub.buffs, stub.items, stub.handles, stub.storage = {}, {}, {}, {}
  stub.random, stub.attr_rate, stub.names = {}, {}, {}
  stub.ui_open, stub.ui_set, stub.ui_closed, stub.hints = {}, {}, {}, {}
  calls, handlers = {}, {}
  buff_ops, attr_ops, attr_sum, hint_ops, in_event = 0, 0, {}, 0, false
  for _, t in pairs(db) do wipe(t) end
end

local function reset_modules()
  for _, mod in pairs(cache) do
    if type(mod) == "table" and type(mod._reset) == "function" then mod._reset() end
  end
end

function reset()
  fresh()
  reset_modules()
end

function activate(key)
  local St = require("pact.state")
  assert(St.sign(key), "activate: sign refused")
  local s = St.get()
  s.st = "active"
  store.set("pact_state", s)
end

function reset_writes()
  calls, buff_ops, attr_ops, attr_sum, hint_ops = {}, 0, 0, {}, 0
  stub.buffs, stub.hints = {}, {}
  stub.ui_open, stub.ui_set, stub.ui_closed = {}, {}, {}
end

local function tick()
  if not in_event then return end
  buff_ops = buff_ops + 1
  if buff_ops > 3 then error("buff limit 3", 3) end
end

local function rec(name, ...)
  local list = calls[name]
  if not list then
    list = {}
    calls[name] = list
  end
  list[#list + 1] = { ... }
end

function called(name)
  return calls[name] or {}
end


local EVENTS = {}
for name in ([[action_done action_start attr_change buff_gained buff_lost container_open
cook_done craft_done day_settle day_start explore_end explore_return explore_start
explore_tick furniture_built furniture_removed game_over game_start hour_start
item_pickup item_used map_change neighbor_gift neighbor_return order_done pet_interact
plant_harvest plant_sow power_change proficiency_up riot_start setting_change
story_choice story_done story_fire timer trade_done wave_end wave_start
weather_change]]):gmatch("%S+") do
  EVENTS[name] = true
end

function fire(name, e)
  local list = handlers[name] or {}
  buff_ops, attr_ops, attr_sum, hint_ops, in_event = 0, 0, {}, 0, true
  for _, fn in ipairs(list) do
    local ok, err = pcall(fn, e)
    if not ok then
      in_event = false
      error(err, 0)
    end
  end
  in_event = false
end

function reload_main()
  for name in pairs(cache) do cache[name] = nil end
  handlers = {}
  require("main")
end

event = {
  on = function(name, fn)
    if not EVENTS[name] then error("unknown event: " .. tostring(name), 3) end
    local list = handlers[name]
    if not list then
      list = {}
      handlers[name] = list
    end
    list[#list + 1] = fn
  end,
  emit = function() return true end,
}


local function path_of(name)
  if name:sub(1, 9) == "fixtures." then
    return FIX .. "/" .. name:sub(10):gsub("%.", "/") .. ".lua"
  end
  return MOD .. "/" .. name:gsub("%.", "/") .. ".lua"
end

function require(name)
  local cached = cache[name]
  if cached ~= nil then return cached end
  local chunk = assert(lua_load(READ(path_of(name)), "@" .. name, "t", _G))
  local mod = chunk()
  cache[name] = mod == nil and true or mod
  return mod
end


local PLAYER = 1

actor = {
  player = function() return PLAYER end,
  is_player = function(a) return a == PLAYER end,
  exists = function() return true end,
  state = function()
    return { sleeping = stub.sleeping, busy = false, moving = false, manual_queued = false }
  end,
  npcs = function() return {} end,
}

attr = {
  get = function(a, name) return stub.attrs[name] end,
  max = function(a, name) return stub.caps[name] end,
  add = function(a, name, delta)
    if delta ~= math.floor(delta) then error("attr.add: delta must be an integer", 3) end
    if delta < -50 or delta > 50 then error("attr.add: delta out of range", 3) end
    if in_event then
      attr_ops = attr_ops + 1
      if attr_ops > 5 then error("attr limit 5", 3) end
      attr_sum[name] = (attr_sum[name] or 0) + delta
      if math.abs(attr_sum[name]) > 50 then error("attr limit 50 on " .. name, 3) end
    end
    rec("attr.add", a, name, delta)
    local cur = stub.attrs[name]
    local v = cur + delta * (stub.attr_rate[name] or 1)
    if v < 0 then v = 0 end
    if v > stub.caps[name] then v = stub.caps[name] end
    stub.attrs[name] = v
    return v - cur
  end,
}

buff = {
  has = function(a, b) return stub.buffs[b] == true end,
  add = function(a, b, options)
    tick()
    rec("buff.add", a, b, options)
    stub.buffs[b] = true
    return true
  end,
  remove = function(a, b)
    tick()
    rec("buff.remove", a, b)
    if not stub.buffs[b] then return nil, "not_found" end
    stub.buffs[b] = nil
    return true
  end,
  extend = function(a, b)
    tick()
    rec("buff.extend", a, b)
    return 0
  end,
  remaining = function(a, b) return stub.buffs[b] and -1 or 0 end,
  layers = function() return 1 end,
  list = function()
    local t = {}
    for b in pairs(stub.buffs) do t[#t + 1] = { buff = b, remain = -1, layers = 1 } end
    table.sort(t, function(x, y) return x.buff < y.buff end)
    return t
  end,
}

inv = {
  add = function(item, n, options)
    rec("inv.add", item, n, options)
    local fit = math.min(n, stub.bag_space)
    local rest = n - fit
    if fit > 0 then
      stub.bag_space = stub.bag_space - fit
      local found
      for _, it in ipairs(stub.bag) do
        if it.item == item then found = it end
      end
      if found then
        found.count = found.count + fit
      else
        stub.bag[#stub.bag + 1] = { item = item, count = fit }
      end
    end
    if rest <= 0 then return n end
    if not (options and options.drop) then return fit end
    for _ = 1, rest do
      stub.ground[#stub.ground + 1] = item
    end
    return n
  end,
  remove = function(item, n)
    rec("inv.remove", item, n)
    for i, it in ipairs(stub.bag) do
      if it.item == item then
        if it.count < n then return nil, "not_enough" end
        it.count = it.count - n
        if it.count == 0 then table.remove(stub.bag, i) end
        stub.bag_space = stub.bag_space + n
        return true
      end
    end
    return nil, "not_enough"
  end,
  count = function(item)
    local n = 0
    for _, it in ipairs(stub.bag) do
      if it.item == item then n = n + it.count end
    end
    return n
  end,
  list = function()
    local t = {}
    for i, it in ipairs(stub.bag) do t[i] = { item = it.item, count = it.count } end
    return t
  end,
  items = function() return {} end,
  home_count = function() return 0 end,
}

time = {
  day = function() return stub.day end,
  hour = function() return stub.hour end,
  minute = function() return stub.min end,
  phase = function() return stub.phase end,
  until_disaster = function() return nil end,
  after = function(minutes, tag)
    rec("time.after", minutes, tag)
    return true
  end,
  set_speed = function() return true end,
  speed = function() return nil end,
}

weather = { get = function() return { rain = false, cold = 0, light = 1 } end }

wave = { get = function() return stub.wave end }

game = { info = function() return { mode = "story", turn = 0, explore = false } end }

player = {
  money = function() return 0 end,
  protagonist = function() return "workingboy" end,
  survival_points = function() return 0 end,
}

item = {
  info = function(ref)
    local it = stub.items[ref]
    if not it then return nil, "not_found" end
    return copy(it)
  end,
}

furniture = {
  list = function(ref)
    if type(ref) ~= "number" then error("furniture of a mod that is not a declared dependency", 3) end
    return stub.handles[ref] or {}
  end,
  items = function(h) return copy(stub.storage[h]) end,
  count = function(ref)
    if type(ref) ~= "number" then error("furniture of a mod that is not a declared dependency", 3) end
    local h = stub.handles[ref]
    return h and #h or 0
  end,
  exists = function() return true end,
}

name = { get = function(kind, ref) return stub.names[ref] end }

recipe = {
  unlock = function(r)
    rec("recipe.unlock", r)
    return true
  end,
  known = function() return false end,
}
cooking = { unlock = function() return true end, known = function() return false end }


local function check_text(key, ...)
  if type(key) ~= "string" then error("hint: key must be a string", 4) end
  if not TEXTS[key] then error("hint: text key not declared: " .. key, 4) end
  for i = 1, select("#", ...) do
    if select(i, ...) == nil then error("hint: nil argument", 4) end
  end
end

local function recorder(kind, counted)
  return function(key, ...)
    if counted and in_event then
      hint_ops = hint_ops + 1
      if hint_ops > 3 then error("hint limit 3", 4) end
    end
    check_text(key, ...)
    rec(kind, key, ...)
    stub.hints[#stub.hints + 1] = { key, ... }
    return true
  end
end
hint = { show = recorder("hint.show", true), float = recorder("hint.float", true) }
talk = { say = recorder("talk.say") }
sound = { play = function() return true end }

local function check_win(win, path, value)
  local paths = WIN_PATHS[win]
  if not paths then error("ui: unknown window " .. tostring(win), 4) end
  if not paths[path] then error("ui: " .. win .. "." .. tostring(path) .. " is not used by this window", 4) end
  local max = WIN_ROWS[win][path]
  if max and type(value) == "table" and #value > max then
    error("ui: " .. win .. "." .. path .. " has " .. #value .. " rows, max " .. max, 4)
  end
end

ui = {
  open = function(win, data)
    for path, value in pairs(data or {}) do check_win(win, path, value) end
    rec("ui.open", win, data)
    stub.ui_open[#stub.ui_open + 1] = { win, data }
    return true
  end,
  set = function(win, path, value)
    check_win(win, path, value)
    rec("ui.set", win, path, value)
    stub.ui_set[#stub.ui_set + 1] = { win, path, value }
    return true
  end,
  close = function(win)
    rec("ui.close", win)
    stub.ui_closed[#stub.ui_closed + 1] = win
    return true
  end,
}


local function is_int(n)
  return type(n) == "number" and n == n and n ~= math.huge and n ~= -math.huge and n == math.floor(n)
end

local function check_storable(v, depth)
  local vt = type(v)
  if vt == "nil" or vt == "boolean" or vt == "string" then return end
  if vt == "number" then
    if v ~= v or v == math.huge or v == -math.huge then error("store.set: bad argument #2", 4) end
    return
  end
  if vt ~= "table" or depth >= 4 then error("store.set: bad argument #2", 4) end
  local str_count, int_count, max_int = 0, 0, 0
  for key, val in pairs(v) do
    local kt = type(key)
    if kt == "string" then
      str_count = str_count + 1
    elseif is_int(key) then
      if key < 1 then error("store.set: bad argument #2", 4) end
      int_count = int_count + 1
      if key > max_int then max_int = key end
    else
      error("store.set: bad argument #2", 4)
    end
    check_storable(val, depth + 1)
  end
  if int_count > 0 and (str_count > 0 or max_int ~= int_count) then
    error("store.set: bad argument #2", 4)
  end
end

local function kv(t)
  return {
    get = function(k) return copy(t[k]) end,
    set = function(k, v)
      check_storable(v, 0)
      t[k] = copy(v)
      return true
    end,
    keys = function()
      local r = {}
      for k in pairs(t) do r[#r + 1] = k end
      table.sort(r)
      return r
    end,
  }
end
store = kv(db.store)
store.get_from = function() error("no dependencies in tests") end

local function json(v)
  local t = type(v)
  if t == "string" then return '"' .. v .. '"' end
  if t == "number" then return string.format("%.14g", v) end
  if t ~= "table" then return tostring(v) end
  local parts = {}
  for k, x in pairs(v) do
    parts[#parts + 1] = '"' .. tostring(k) .. '":' .. json(x)
  end
  return "{" .. table.concat(parts, ",") .. "}"
end

function stored_bytes(key)
  local v = db.store[key]
  return v and #json(v) or 0
end
profile = kv(db.profile)

counter = {
  get = function(name) return db.counter[name] or 0 end,
  add = function(name, n)
    db.counter[name] = (db.counter[name] or 0) + n
    return db.counter[name]
  end,
  set = function(name, v)
    db.counter[name] = v
    return true
  end,
}

tag = {
  has = function(name) return db.tag[name] == true end,
  add = function(name)
    db.tag[name] = true
    return true
  end,
  remove = function(name)
    db.tag[name] = nil
    return true
  end,
}


math.random = function(m, n)
  if #stub.random > 0 then return table.remove(stub.random, 1) end
  if not m then return 0 end
  return n and m or 1
end

local BLOCKS = data_blocks
data_blocks = nil
WIN_PATHS, WIN_ROWS, TEXTS = {}, {}, {}

local function scan(node, paths, rows)
  if type(node) ~= "table" then return end
  if node.bind == "win" and node.name then paths[node.name] = true end
  if node.type == "list" and node.name and node.maxRows then rows[node.name] = node.maxRows end
  for _, v in pairs(node) do
    if type(v) == "table" then scan(v, paths, rows) end
  end
end
for _, w in ipairs(BLOCKS.windows or {}) do
  WIN_PATHS[w.key], WIN_ROWS[w.key] = {}, {}
  scan(w.root, WIN_PATHS[w.key], WIN_ROWS[w.key])
end
for _, t in ipairs(BLOCKS.texts or {}) do TEXTS[t.key] = true end

DATA = {}
function DATA.get(block, ref)
  local _, key = ref:match("^(%a+):(.+)$")
  for _, entry in ipairs(BLOCKS[block] or {}) do
    if entry.key == key then return entry end
  end
  return nil
end

io, os, debug, package, loadfile, dofile, load, string.dump = nil, nil, nil, nil, nil, nil, nil, nil
collectgarbage = function() end

fresh()
