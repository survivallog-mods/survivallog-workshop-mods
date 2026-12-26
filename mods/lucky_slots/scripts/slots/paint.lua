local C = require("slots.cabinet")
local P = {}

local FADE = { { 105, 10, 0.34 }, { 112, 6, 0.14 }, { 211, 10, 0.34 }, { 204, 6, 0.14 } }

local function round(value)
  return math.floor(value * 10 + 0.5) / 10
end

local function window_x(i)
  return C.WIN.x + (i - 1) * C.WIN.gap
end

function P.symbols(ops, strips, moved)
  local half = C.SIZE / 2
  for i = 1, 3 do
    local d = moved[i]
    local base = math.floor(d)
    for k = base - 2, base + 2 do
      local y = C.PAY_Y + (d - k) * C.PITCH
      if y + half > C.BEZEL_Y and y - half < C.BEZEL_Y + C.BEZEL_H then
        ops[#ops + 1] = { op = "icon", icon = C.NAMES[strips[i][k + 3]], x = window_x(i) + (C.WIN.w - C.SIZE) / 2,
          y = round(y - half), w = C.SIZE, h = C.SIZE }
      end
    end
  end
end

function P.frame(ops, landed, title)
  local bottom = C.WIN.y + C.WIN.h
  for i = 1, 3 do
    local x = window_x(i)
    ops[#ops + 1] = { op = "rect", x = x, y = C.MASK_Y, w = C.WIN.w, h = C.WIN.y - C.MASK_Y, fill = C.COLORS.panel }
    ops[#ops + 1] = { op = "rect", x = x, y = bottom, w = C.WIN.w, h = C.H - bottom, fill = C.COLORS.bezel }
    if landed and landed[i] then
      ops[#ops + 1] = { op = "rect", x = x, y = C.WIN.y, w = C.WIN.w, h = C.WIN.h, stroke = C.COLORS.gold, lw = 3 }
    end
    for _, band in ipairs(FADE) do
      ops[#ops + 1] = { op = "line", x1 = x + 1, y1 = band[1], x2 = x + C.WIN.w - 1, y2 = band[1], stroke = C.COLORS.bezel, lw = band[2], alpha = band[3] }
    end
  end
  local m = C.MARQUEE
  ops[#ops + 1] = { op = "rect", x = m.x, y = m.y, w = m.w, h = m.h, fill = C.COLORS.sign, stroke = C.COLORS.trim, lw = 2, r = 10 }
  ops[#ops + 1] = { op = "text", x = m.x + m.w / 2, y = m.y + m.h / 2, text = title or C.TITLE, size = title and 30 or 26,
    fill = title and C.COLORS.prize or C.COLORS.title, align = "center", bold = true }
end

function P.band(ops, alpha)
  local x0, x1 = C.WIN.x, C.WIN.x + 2 * C.WIN.gap + C.WIN.w
  local y0, y1 = C.PAY_Y - 33, C.PAY_Y + 33
  ops[#ops + 1] = { op = "tri", x1 = x0, y1 = y0, x2 = x1, y2 = y0, x3 = x1, y3 = y1, fill = C.COLORS.gold, alpha = alpha }
  ops[#ops + 1] = { op = "tri", x1 = x0, y1 = y0, x2 = x1, y2 = y1, x3 = x0, y3 = y1, fill = C.COLORS.gold, alpha = alpha }
end

function P.bulbs(ops, lit, halo)
  for i = 1, C.BULBS do
    local x, y = round(C.BULB_X + (i - 1) * C.BULB_STEP), C.BULB_Y
    if halo and lit(i) then
      ops[#ops + 1] = { op = "icon", icon = "glow", x = x - 14, y = y - 14, w = 28, h = 28, alpha = halo, blend = "add" }
    end
    ops[#ops + 1] = { op = "circle", x = x, y = y, r = C.BULB_R, fill = lit(i) and C.COLORS.on or C.COLORS.off }
  end
end

function P.lever(ops, angle)
  local L = C.LEVER
  local turn = math.rad(angle)
  local x, y = round(L.x + L.arm * math.sin(turn)), round(L.y - L.arm * math.cos(turn))
  ops[#ops + 1] = { op = "line", x1 = L.x, y1 = L.y, x2 = x, y2 = y, stroke = C.COLORS.arm, lw = 6 }
  ops[#ops + 1] = { op = "circle", x = x, y = y, r = L.ball, fill = C.COLORS.ball }
  ops[#ops + 1] = { op = "circle", x = x - 3, y = y - 3, r = 3, fill = C.COLORS.shine }
end

return P
