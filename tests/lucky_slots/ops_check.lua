local FIELDS = {
  rect = { need = { x = 1, y = 1, w = 1, h = 1 }, ok = { fill = 1, stroke = 1, lw = 1, r = 1 } },
  line = { need = { x1 = 1, y1 = 1, x2 = 1, y2 = 1, stroke = 1 }, ok = { lw = 1, dash = 1, alpha = 1, blend = 1 } },
  circle = { need = { x = 1, y = 1, r = 1 }, ok = { fill = 1, stroke = 1, lw = 1 } },
  arc = { need = { x = 1, y = 1, r = 1, a0 = 1, a1 = 1 }, ok = { fill = 1, stroke = 1, lw = 1, alpha = 1, blend = 1 } },
  tri = { need = { x1 = 1, y1 = 1, x2 = 1, y2 = 1, x3 = 1, y3 = 1 }, ok = { fill = 1, stroke = 1, alpha = 1, blend = 1 } },
  text = { need = { x = 1, y = 1, text = 1, size = 1, fill = 1 }, ok = { align = 1, bold = 1 } },
  icon = { need = { x = 1, y = 1, w = 1, h = 1, icon = 1 }, ok = { alpha = 1, rotation = 1, pivotX = 1, pivotY = 1, blend = 1 } },
  image = { need = { x = 1, y = 1, w = 1, h = 1, image = 1 }, ok = { frame = 1, alpha = 1, rotation = 1, pivotX = 1, pivotY = 1, blend = 1 } },
}
local COLORS = { normal = 1, muted = 1, good = 1, warn = 1, bad = 1, accent = 1, card = 1, border = 1 }
local HEX = { ["0"] = 1, ["1"] = 1, ["2"] = 1, ["3"] = 1, ["4"] = 1, ["5"] = 1, ["6"] = 1, ["7"] = 1, ["8"] = 1, ["9"] = 1,
              a = 1, b = 1, c = 1, d = 1, e = 1, f = 1, A = 1, B = 1, C = 1, D = 1, E = 1, F = 1 }

local function canvas()
  local window = DATA.get("windows", "windows:slot_machine")
  for _, child in ipairs(window.root.children) do
    if child.type == "canvas" then return child end
  end
end

local function color(value)
  if COLORS[value] then return true end
  if type(value) ~= "string" or #value ~= 7 or value:sub(1, 1) ~= "#" then return false end
  for index = 2, 7 do
    if not HEX[value:sub(index, index)] then return false end
  end
  return true
end

local function number(value)
  return type(value) == "number" and value == value and value ~= math.huge and value ~= -math.huge
end

return function(ops)
  local board = canvas()
  assert(type(ops) == "table", "画布要写一张指令表")
  assert(#ops > 0, "画布指令不能是空的")
  assert(#ops <= board.maxOps, "画布指令有 " .. #ops .. " 条，超过 maxOps " .. board.maxOps)
  for i, op in ipairs(ops) do
    local rule = type(op) == "table" and FIELDS[op.op] or nil
    assert(rule, "第 " .. i .. " 条指令的 op 不认识：" .. tostring(type(op) == "table" and op.op or op))
    local fields, has_fill, has_stroke = 0, false, false
    for key, value in pairs(op) do
      fields = fields + 1
      if key ~= "op" then
        assert(rule.need[key] or rule.ok[key], "第 " .. i .. " 条 " .. op.op .. " 多了字段 " .. tostring(key))
        if key == "fill" or key == "stroke" then
          assert(color(value), "第 " .. i .. " 条的 " .. key .. " 不是合法颜色：" .. tostring(value))
          has_fill, has_stroke = has_fill or key == "fill", has_stroke or key == "stroke"
        elseif key == "text" then
          assert(type(value) == "string" and #value <= 64, "第 " .. i .. " 条的 text 要是 64 字以内的字符串")
        elseif key == "icon" or key == "image" then
          assert(board.icons[value], "第 " .. i .. " 条用的 " .. key .. " 不在画布的表里：" .. tostring(value))
        elseif key == "blend" then
          assert(value == "add" or value == "normal", "第 " .. i .. " 条的 blend 只能是 add 或 normal")
        elseif key == "align" then
          assert(value == "start" or value == "center" or value == "end", "第 " .. i .. " 条的 align 不认识")
        elseif key == "bold" then
          assert(type(value) == "boolean", "第 " .. i .. " 条的 bold 要是布尔值")
        else
          assert(number(value), "第 " .. i .. " 条的 " .. key .. " 要是有限的数：" .. tostring(value))
        end
      end
    end
    for key in pairs(rule.need) do
      assert(op[key] ~= nil, "第 " .. i .. " 条 " .. op.op .. " 缺字段 " .. key)
    end
    assert(fields <= (op.op == "image" and 12 or 11), "第 " .. i .. " 条有 " .. fields .. " 个字段，超过上限")
    assert(op.op ~= "rect" and op.op ~= "circle" and op.op ~= "arc" and op.op ~= "tri" or has_fill or has_stroke,
      "第 " .. i .. " 条 " .. op.op .. " 既没有 fill 也没有 stroke")
    if op.lw then assert(op.lw >= 0.5 and op.lw <= 16, "第 " .. i .. " 条的线宽超范围") end
    if op.alpha then assert(op.alpha >= 0 and op.alpha <= 1, "第 " .. i .. " 条的透明度超范围") end
    if op.size then assert(op.size >= 8 and op.size <= 64, "第 " .. i .. " 条的字号超范围") end
    if op.rotation then assert(number(op.rotation), "第 " .. i .. " 条的 rotation 要是数") end
  end
end
