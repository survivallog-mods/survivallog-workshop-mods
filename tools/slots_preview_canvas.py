"""在游戏外预览老虎机画布：用 Lua 5.2 跑真实的脚本模块，截下每帧的绘图指令，画成连拍图。

uv run --no-project --with lupa --with pillow python tools/slots_preview_canvas.py
"""
import json
import random
import sys
from pathlib import Path

from lupa import lua52
from PIL import Image, ImageChops, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "mods" / "lucky_slots"
OUT = ROOT / "docs" / "lucky_slots" / "prototype"
TITLE_FONT, TEXT_FONT, CJK_FONT = "C:/Windows/Fonts/georgiab.ttf", "C:/Windows/Fonts/georgia.ttf", "C:/Windows/Fonts/msyhbd.ttc"
TICK, WIN = 33, "slot_machine"

SANDBOX = """
cache = {}
function require(name)
  if cache[name] then return cache[name] end
  local module = assert(loadfile(scripts .. "/" .. string.gsub(name, "%.", "/") .. ".lua"))()
  cache[name] = module
  return module
end
art = nil
ui = {
  set = function(win, path, value) if path == "art" then art = value end end,
  after = function() return true end, fx = function() return true end, play = function() return true end,
  open = function() return true end,
}
hint = { show = function() return true end, float = function() return true end }
sound = { play = function() return true end }
saved = {}
store = { get = function(k) return saved[k] end, set = function(k, v) saved[k] = v end }
time = { phase = function() return "pre" end }
player = { money = function() return 1000 end }
money = { pay = function() return true end, give = function() return true end }
math.random = function(a, b) return pick(a, b) end
"""

SCENES = {
    "lose": ([9000], [33, 297, 693, 1089, 1320, 1551, 1914], 0),
    "tease": ([7000, 10, 1, 3], [33, 594, 1155, 1485, 1914, 2310, 2673, 2805], 0),
    "jackpot": ([0], [693, 1485, 2310, 2805], 1),
}


def plain(value):
    if not hasattr(value, "items"):
        return value
    items = {key: plain(item) for key, item in value.items()}
    if items and set(items) == set(range(1, len(items) + 1)):
        return [items[index] for index in range(1, len(items) + 1)]
    return items


def walk(node):
    yield node
    for value in node.values() if isinstance(node, dict) else []:
        if isinstance(value, dict):
            yield from walk(value)
        elif isinstance(value, list):
            for item in value:
                yield from walk(item)


def canvas(window_key, canvas_id):
    doc = json.loads((MOD / "data" / "slots_windows.json").read_text(encoding="utf-8"))
    board = next(node for window in doc["windows"] if window["key"] == window_key
                 for node in walk(window["root"]) if node.get("type") == "canvas" and node.get("id") == canvas_id)
    return board["ops"], board["icons"], (board["w"], board["h"])


THEME = {"normal": (233, 229, 222), "muted": (160, 152, 146), "good": (108, 200, 120), "warn": (240, 180, 70),
         "bad": (235, 96, 84), "accent": (232, 196, 110), "card": (42, 36, 36), "border": (84, 72, 68)}
PANEL = (31, 28, 29)


def rgb(color):
    return THEME[color] if color in THEME else tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def paint(image, op, icons):
    kind = op["op"]
    layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
    if kind == "icon":
        picture = Image.open(MOD / icons[op["icon"]]).convert("RGBA").resize((round(op["w"]), round(op["h"])), Image.LANCZOS)
        layer.paste(picture, (round(op["x"]), round(op["y"])), picture)
    else:
        artist = ImageDraw.Draw(layer)
        fill = rgb(op["fill"]) + (255,) if "fill" in op else None
        stroke = rgb(op["stroke"]) + (255,) if "stroke" in op else None
        if kind == "rect":
            artist.rounded_rectangle((round(op["x"]), round(op["y"]), round(op["x"] + op["w"]), round(op["y"] + op["h"])),
                                     radius=round(op.get("r", 0)), fill=fill, outline=stroke, width=round(op.get("lw", 1)))
        elif kind == "circle":
            artist.ellipse((op["x"] - op["r"], op["y"] - op["r"], op["x"] + op["r"], op["y"] + op["r"]), fill=fill, outline=stroke, width=round(op.get("lw", 1)))
        elif kind == "tri":
            artist.polygon([(op["x1"], op["y1"]), (op["x2"], op["y2"]), (op["x3"], op["y3"])], fill=fill)
        elif kind == "line":
            artist.line([(op["x1"], op["y1"]), (op["x2"], op["y2"])], fill=stroke, width=round(op.get("lw", 1)))
        elif kind == "text":
            words = op["text"] if isinstance(op["text"], str) else op["text"]["zh"]
            font = ImageFont.truetype(CJK_FONT if any(ord(ch) > 127 for ch in words) else TITLE_FONT if op.get("bold") else TEXT_FONT, op["size"])
            artist.text((op["x"], op["y"]), words, font=font, fill=fill, anchor={"center": "mm", "end": "rm"}.get(op.get("align"), "lm"))
        else:
            raise SystemExit(f"预览还不认识 {kind} 指令")
    if op.get("alpha", 1) < 1:
        layer.putalpha(layer.getchannel("A").point(lambda value: int(value * op["alpha"])))
    if op.get("blend") == "add":
        lit = Image.new("RGBA", image.size, (0, 0, 0, 255))
        lit.alpha_composite(layer)
        return ImageChops.add(image, lit)
    image.alpha_composite(layer)
    return image


def render(ops, static, icons, size):
    image = Image.new("RGBA", size, (0, 0, 0, 0))
    for op in list(static) + list(ops):
        image = paint(image, op, icons)
    return image


def session(queue, seed):
    runtime = lua52.LuaRuntime(unpack_returned_tuples=True)
    pool, luck = list(queue), random.Random(seed)

    def pick(low, high=None):
        return pool.pop(0) if pool else luck.randint(low, high or low)

    runtime.globals().scripts = (MOD / "scripts").as_posix()
    runtime.globals().pick = pick
    runtime.execute(SANDBOX)
    hook = runtime.eval("function(e) require('slot_machine').on_ui(e) end")
    current = runtime.eval("function() return art end")

    def fire(**event):
        hook(runtime.table_from(event))
        return plain(current())

    return fire


def scene(queue, moments, idle_ticks):
    fire = session(queue, 7)
    shots = [("open", fire(win=WIN, open=True))]
    fire(win=WIN, node="spin")
    wanted, tick = sorted(moments), 0
    while wanted and tick < 200:
        tick += 1
        ops = fire(win=WIN, node="spin", timer=True)
        while wanted and tick * TICK >= wanted[0] - TICK / 2:
            shots.append((f"{wanted.pop(0)}ms", ops))
    for _ in range(idle_ticks):
        shots.append(("claimed", fire(win=WIN, node="claim")))
    return shots


def board(shots, static, icons, size):
    columns, label, scale = 4, 24, 1.25
    width, height = round(size[0] * scale), round(size[1] * scale)
    rows = (len(shots) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * (width + 10) + 10, rows * (height + label + 10) + 10), (236, 232, 226))
    font = ImageFont.truetype(TEXT_FONT, 17)
    for index, (name, ops) in enumerate(shots):
        x, y = 10 + (index % columns) * (width + 10), 10 + (index // columns) * (height + label + 10)
        picture = render(ops, static, icons, size).convert("RGB")
        if scale != 1:
            picture = picture.resize((width, height), Image.LANCZOS)
        sheet.paste(picture, (x, y + label))
        ImageDraw.Draw(sheet).text((x, y + 2), f"{name}  ({len(ops)} ops)", font=font, fill=(40, 36, 34))
    return sheet


def main():
    static, icons, size = canvas("slot_machine", "machine")
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (queue, moments, idle_ticks) in SCENES.items():
        shots = scene(queue, moments, idle_ticks)
        board(shots, static, icons, size).save(OUT / f"canvas_{name}.png")
        print(f"PREVIEW_OK {name}: " + " ".join(f"{tag}={len(ops)}" for tag, ops in shots))
    table, table_icons, table_size = canvas("slot_paytable", "prizes")
    picture = Image.new("RGBA", table_size, PANEL + (255,))
    picture.alpha_composite(render([], table, table_icons, table_size))
    picture = picture.convert("RGB")
    picture = picture.resize((round(picture.width * 1.4), round(picture.height * 1.4)), Image.LANCZOS)
    picture.save(OUT / "canvas_paytable.png")
    print(f"PREVIEW_OK paytable: {len(table)} ops")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
