local S = {}

S.FLOOR = 50
S.UP_DENOMS = { 1, 2, 4, 8 }
for _ = 1, 30 do
  S.UP_DENOMS[#S.UP_DENOMS + 1] = 15
end
S.DOWN_DENOMS = { 1, 2, 4, 8, 16, 20, 20, 20, 20, 20, 20 }

local DIMS = { "satiety", "morale", "stamina" }

function S.key_up(i)
  return "buff:pact_cap_up_" .. (i < 10 and "0" .. i or tostring(i))
end

function S.key_down(i)
  return "buff:pact_cap_down_" .. i
end

function S.decompose(denoms, n)
  local set = {}
  for i = #denoms, 1, -1 do
    if denoms[i] <= n then
      set[i] = true
      n = n - denoms[i]
      if n <= 0 then break end
    end
  end
  return set
end

function S.plan(up_now, down_now, up_target, down_target)
  local ops = {}
  for i in pairs(down_now) do
    if not down_target[i] then ops[#ops + 1] = { op = "remove", key = S.key_down(i) } end
  end
  for i in pairs(up_now) do
    if not up_target[i] then ops[#ops + 1] = { op = "remove", key = S.key_up(i) } end
  end
  for i in pairs(up_target) do
    if not up_now[i] then ops[#ops + 1] = { op = "add", key = S.key_up(i) } end
  end
  for i in pairs(down_target) do
    if not down_now[i] then ops[#ops + 1] = { op = "add", key = S.key_down(i) } end
  end
  return ops
end

function S.first(ops, n)
  local head = {}
  for i = 1, math.min(n, #ops) do
    head[i] = ops[i]
  end
  return head
end

function S.reward(cap, gain)
  local used = math.min(cap.down, gain)
  return { up = cap.up + gain - used, down = cap.down - used }
end

local function max_depth(cap, caps_now)
  local depth
  for _, name in ipairs(DIMS) do
    local room = caps_now[name] - cap.up + cap.down - S.FLOOR
    if not depth or room < depth then depth = room end
  end
  return depth < 0 and 0 or depth
end

function S.penalty(cap, loss, caps_now)
  local used = math.min(cap.up, loss)
  local limit = math.max(cap.down, max_depth(cap, caps_now))
  return { up = cap.up - used, down = math.min(cap.down + loss - used, limit) }
end

function S.voided(cap, depth, caps_now)
  return { up = 0, down = math.min(math.max(cap.down, depth), math.max(cap.down, max_depth(cap, caps_now))) }
end

function S.read_live()
  local live = { up = {}, down = {} }
  for i = 1, #S.UP_DENOMS do
    if buff.has(actor.player(), S.key_up(i)) then live.up[i] = true end
  end
  for i = 1, #S.DOWN_DENOMS do
    if buff.has(actor.player(), S.key_down(i)) then live.down[i] = true end
  end
  return live
end

function S.sync(budget, cap)
  if budget <= 0 then return 0 end
  local live = S.read_live()
  local ops = S.plan(live.up, live.down, S.decompose(S.UP_DENOMS, cap.up), S.decompose(S.DOWN_DENOMS, cap.down))
  local head = S.first(ops, budget)
  for _, op in ipairs(head) do
    if op.op == "add" then
      buff.add(actor.player(), op.key)
    else
      buff.remove(actor.player(), op.key)
    end
  end
  return #head
end

return S
