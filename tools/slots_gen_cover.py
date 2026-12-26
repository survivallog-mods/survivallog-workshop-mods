"""拼幸运老虎机的创意工坊封面：深蓝黑底、暖金光晕和光束、标题和卖点、机台主图、滚轮窗、金币。输出 1280 × 1280 的 preview.jpg。

缩成列表里的小图也要看得清，所以底色和红色的机台拉开明暗，图形大、碎细节少。

先渲染主图（1800 像素、透明底、带灯光）：
blender -b --python-exit-code 1 --python tools/slots_render.py -- mods/lucky_slots/models/slot_machine.glb docs/lucky_slots/prototype/cover_hero.png hero
python tools/slots_gen_cover.py
"""
import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "mods" / "lucky_slots"
HERO = ROOT / "docs" / "lucky_slots" / "prototype" / "cover_hero.png"
OUT = MOD / "preview.jpg"
FONTS = "C:/Windows/Fonts/"
SIZE = 1280
GOLD, CREAM, WHITE, INK, RED = (255, 211, 77), (255, 236, 170), (255, 255, 255), (14, 14, 16), (40, 20, 10)
HIGHLIGHTS = (("01", "摇一次 $50"), ("02", "中奖率 61%"), ("03", "大奖 $1,000"))


def cjk(size, weight=700):
    font = ImageFont.truetype(FONTS + "NotoSansSC-VF.ttf", size)
    values = []
    for axis in font.get_variation_axes():
        name = axis["name"].decode() if isinstance(axis["name"], bytes) else axis["name"]
        values.append(weight if "Weight" in name else axis["default"])
    font.set_variation_by_axes(values)
    return font


def latin(size, bold=True):
    return ImageFont.truetype(FONTS + ("ariblk.ttf" if bold else "arial.ttf"), size)


def backdrop():
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    distance = np.clip(np.hypot((xx - 640) / 860, (yy - 790) / 720), 0, 1)[..., None]
    inner, outer = np.array([178, 100, 42]), np.array([18, 24, 46])
    return Image.fromarray((inner + (outer - inner) * distance ** 0.75).astype(np.uint8)).convert("RGBA")


def rays():
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw, reach = ImageDraw.Draw(layer), 1800
    random.seed(7)
    for i in range(44):
        angle = math.radians(i * 360 / 44 + random.uniform(-2, 2))
        half = math.radians(random.uniform(1.5, 3.2))
        edges = [(640 + reach * math.cos(angle + turn), 800 + reach * math.sin(angle + turn)) for turn in (-half, half)]
        draw.polygon([(640, 800)] + edges, fill=GOLD + (random.randint(40, 86),))
    return layer.filter(ImageFilter.GaussianBlur(9))


def glow(center, radius, color, strength):
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    distance = np.clip(np.hypot(xx - center[0], yy - center[1]) / radius, 0, 1)
    alpha = ((1 - distance) ** 1.8 * strength).astype(np.uint8)
    return Image.fromarray(np.dstack([np.full((SIZE, SIZE, 3), color, dtype=np.uint8), alpha]), "RGBA")


def coins():
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    random.seed(11)
    for _ in range(15):
        x, y, r = random.uniform(330, 950), random.uniform(1140, 1225), random.uniform(26, 44)
        draw.ellipse((x - r, y - r * 0.42, x + r, y + r * 0.42), fill=(176, 112, 22, 255))
        draw.ellipse((x - r, y - r * 0.42 - 13, x + r, y + r * 0.42 - 13), fill=(255, 206, 84, 255))
        draw.ellipse((x - r * 0.55, y - r * 0.28 - 18, x + r * 0.55, y + r * 0.2 - 18), fill=(255, 238, 168, 255))
    return layer


def sparkles():
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    random.seed(5)
    for _ in range(18):
        x, y, r = random.uniform(60, 1220), random.uniform(470, 1100), random.uniform(9, 17)
        if 360 < x < 920 and y > 440:
            continue
        draw.polygon([(x, y - r), (x + r * 0.26, y - r * 0.26), (x + r, y), (x + r * 0.26, y + r * 0.26),
                      (x, y + r), (x - r * 0.26, y + r * 0.26), (x - r, y), (x - r * 0.26, y - r * 0.26)], fill=CREAM + (255,))
    return layer


def text(draw, xy, words, font, fill, stroke=0):
    draw.text(xy, words, font=font, fill=fill, stroke_width=stroke, stroke_fill=(16, 8, 10, 255))


def heading(image):
    draw, x, y = ImageDraw.Draw(image), 72, 58
    text(draw, (x, y), "SURVIVAL LOG · MOD", latin(31), WHITE)
    x += draw.textlength("SURVIVAL LOG · MOD", font=latin(31)) + 26
    pill = cjk(28, 900)
    wide = draw.textlength("原生 MOD", font=pill)
    draw.rounded_rectangle((x, y - 4, x + wide + 48, y + 50), radius=27, fill=GOLD)
    draw.text((x + (wide + 48) / 2, y + 23), "原生 MOD", font=pill, fill=INK, anchor="mm")
    text(draw, (62, 104), "幸运老虎机", cjk(164, 900), WHITE, stroke=7)
    text(draw, (72, 304), "灾前超市里的彩蛋老虎机，中奖率 61%", cjk(54, 800), GOLD, stroke=3)
    x, y = 74, 398
    for number, words in HIGHLIGHTS:
        text(draw, (x, y), number, latin(35), GOLD)
        x += draw.textlength(number, font=latin(35)) + 14
        text(draw, (x, y - 2), words, cjk(35, 700), WHITE)
        x += draw.textlength(words, font=cjk(35, 700)) + 30
        if words != HIGHLIGHTS[-1][1]:
            draw.line((x, y + 4, x, y + 40), fill=(130, 120, 116, 255), width=3)
            x += 34


def reel_window(image):
    x0, y0, x1, y1 = 934, 136, 1208, 294
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((x0, y0, x1, y1), radius=24, fill=(23, 15, 17, 255), outline=GOLD + (255,), width=5)
    draw.rounded_rectangle((x0 + 12, y0 + 12, x1 - 12, y1 - 12), radius=15, fill=(246, 238, 219, 255))
    for i, name in enumerate(("xo", "melon", "xo")):
        picture = Image.open(MOD / "icons" / f"sym_{name}.png").convert("RGBA").resize((128, 128), Image.LANCZOS)
        image.alpha_composite(picture, (x0 + 4 + i * 48, y0 + 14))


def main():
    image = backdrop()
    image.alpha_composite(rays())
    image.alpha_composite(glow((640, 800), 560, (255, 186, 80), 170))
    hero = Image.open(HERO).convert("RGBA")
    hero = hero.resize((940, 940), Image.LANCZOS)
    image.alpha_composite(glow((640, 780), 470, (255, 214, 120), 200))
    shadow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse((330, 1130, 950, 1240), fill=(0, 0, 0, 200))
    image.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(26)))
    image.alpha_composite(hero, (640 - 470, 1262 - 912))
    image.alpha_composite(coins())
    image.alpha_composite(sparkles())
    heading(image)
    reel_window(image)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    image.convert("RGB").save(OUT, "JPEG", quality=93, optimize=True, subsampling=0)
    print("COVER_OK", OUT.stat().st_size)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
