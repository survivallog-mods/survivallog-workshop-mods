local C = {}

C.STATS = { "morale", "satiety", "stamina", "vitality" }
C.TARGET_MORALE = 50
C.TOLERANCE = 3
C.CAP_SLACK = 2
C.MAX_PASSES = 6

function C.delta(stat, cur, cap)
  local target = stat == "morale" and C.TARGET_MORALE or cap
  local low = stat == "vitality" and -20 or -50
  local diff = math.max(low, math.min(50, target - cur))
  if diff < 0 then diff = math.ceil(diff) else diff = math.floor(diff) end
  if diff == 0 then return 0 end
  return diff
end

function C.done(vals, caps)
  for _, stat in ipairs(C.STATS) do
    if stat == "morale" then
      if math.abs(vals[stat] - C.TARGET_MORALE) > C.TOLERANCE then return false end
    elseif vals[stat] < caps[stat] - C.CAP_SLACK then
      return false
    end
  end
  return true
end

function C.read()
  local a = actor.player()
  local vals, caps = {}, {}
  for _, stat in ipairs(C.STATS) do
    vals[stat] = attr.get(a, stat)
    caps[stat] = attr.max(a, stat)
  end
  return vals, caps
end

function C.pass()
  local vals, caps = C.read()
  local a = actor.player()
  for _, stat in ipairs(C.STATS) do
    local diff = C.delta(stat, vals[stat], caps[stat])
    if diff ~= 0 then attr.add(a, stat, diff) end
  end
  local after, after_caps = C.read()
  return C.done(after, after_caps)
end

return C
