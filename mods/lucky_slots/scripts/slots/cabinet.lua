local C = {}

C.W, C.H, C.TITLE = 640, 230, "LUCKY SLOTS"
C.PAY_Y, C.PITCH, C.SIZE = 158, 72, 60
C.MARQUEE = { x = 22, y = 8, w = 514, h = 56 }
C.MASK_Y, C.BEZEL_Y, C.BEZEL_H = 28, 90, 136
C.WIN = { x = 34, y = 100, w = 154, h = 116, gap = 168 }
C.BULBS, C.BULB_X, C.BULB_STEP, C.BULB_Y, C.BULB_R = 16, 42, 31.1, 78, 6
C.LEVER = { x = 584, y = 150, arm = 40, ball = 10, idle = 35, down = 140 }
C.NAMES = { "xo", "melon", "grape", "banana", "apple", "berry" }
C.COLORS = { panel = "#3b1216", sign = "#6e171c", trim = "#e0b341", title = "#ffe08a", prize = "#fff3b0",
              bezel = "#170f11", on = "#fff7c8", off = "#5a4630", gold = "#ffd34d",
              arm = "#d9d2c7", ball = "#d8202f", shine = "#ff9a9a" }

return C
