"""画老虎机滚轮用的六个图案（XO、西瓜、葡萄、香蕉、苹果、草莓），输出 256 像素的透明 PNG。

python tools/slots_gen_symbols.py
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "mods" / "lucky_slots" / "icons"
SHEET = ROOT / "docs" / "lucky_slots" / "prototype" / "symbols_sheet.png"
N, SS = 256, 4
FONT_TITLE, FONT_TEXT = "C:/Windows/Fonts/georgiab.ttf", "C:/Windows/Fonts/georgia.ttf"
SHINE = (255, 255, 255)
SIZE = (N * SS, N * SS)


def blank():
    return Image.new("RGBA", SIZE, (0, 0, 0, 0))


def box(x0, y0, x1, y1):
    return (x0 * SS, y0 * SS, x1 * SS, y1 * SS)


def pt(x, y):
    return (x * SS, y * SS)


def shading(center, radius, stops, direction=None):
    """按离 center 的距离（或沿 direction 的投影）上色，stops 是 (位置 0–1, 颜色)。"""
    yy, xx = np.mgrid[0:SIZE[1], 0:SIZE[0]]
    if direction:
        distance = ((xx - center[0] * SS) * direction[0] + (yy - center[1] * SS) * direction[1]) / (radius * SS)
    else:
        distance = np.hypot(xx - center[0] * SS, yy - center[1] * SS) / (radius * SS)
    places = [place for place, _ in stops]
    rgb = np.stack([np.interp(distance, places, [color[i] for _, color in stops]) for i in range(3)], axis=-1)
    return Image.fromarray(np.clip(rgb + 0.5, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


def shape(draw):
    mask = Image.new("L", SIZE, 0)
    draw(ImageDraw.Draw(mask))
    return mask


def clip(layer, mask):
    return Image.composite(layer, blank(), mask)


def fill(img, color, mask):
    layer = color if isinstance(color, Image.Image) else Image.new("RGBA", SIZE, tuple(color) + (255,))
    img.alpha_composite(clip(layer, mask))


def glow(img, color, blur, draw, alpha=255, mask=None):
    layer = blank()
    draw(ImageDraw.Draw(layer), tuple(color) + (alpha,))
    layer = layer.filter(ImageFilter.GaussianBlur(blur * SS))
    img.alpha_composite(layer if mask is None else clip(layer, mask))


def rounded(mask, radius):
    return mask.filter(ImageFilter.GaussianBlur(radius * SS)).point(lambda value: 255 if value > 127 else 0)


def inside(mask, x, y):
    return mask.getpixel((x * SS, y * SS)) > 0


def bezier(p0, p1, p2, count=28):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in (i / count for i in range(count + 1))]


def leaf(img, root, length, width, angle, color, vein):
    """从 root 沿 angle（度，顺时针，0 指向右）长出一片尖头叶子。"""
    turn = math.radians(angle)
    tip = (root[0] + length * math.cos(turn), root[1] + length * math.sin(turn))
    mid = ((root[0] + tip[0]) / 2, (root[1] + tip[1]) / 2)
    side = (-math.sin(turn) * width / 2, math.cos(turn) * width / 2)
    edge = bezier(root, (mid[0] + side[0], mid[1] + side[1]), tip) + bezier(tip, (mid[0] - side[0], mid[1] - side[1]), root)
    mask = shape(lambda d: d.polygon([pt(x, y) for x, y in edge], fill=255))
    fill(img, shading(root, length, [(0, color[1]), (1, color[0])]), mask)
    end = (root[0] + (tip[0] - root[0]) * 0.85, root[1] + (tip[1] - root[1]) * 0.85)
    line = shape(lambda d: d.line([pt(root[0], root[1]), pt(end[0], end[1])], fill=255, width=2 * SS))
    fill(img, vein, Image.composite(line, Image.new("L", SIZE, 0), mask))


def stick(img, start, end, width, color):
    radius = width / 2
    mask = shape(lambda d: (d.line([pt(start[0], start[1]), pt(end[0], end[1])], fill=255, width=width * SS),
                            d.ellipse(box(end[0] - radius, end[1] - radius, end[0] + radius, end[1] + radius), fill=255),
                            d.ellipse(box(start[0] - radius, start[1] - radius, start[0] + radius, start[1] + radius), fill=255)))
    fill(img, color, mask)


def text(img, words, center, size, color, font):
    ImageDraw.Draw(img).text((center[0] * SS, center[1] * SS), words, font=ImageFont.truetype(font, size * SS), fill=tuple(color) + (255,), anchor="mm")


def apple():
    img = blank()
    stick(img, (128, 80), (142, 30), 13, (92, 56, 30))
    leaf(img, (140, 48), 86, 42, -24, ((112, 202, 86), (40, 124, 42)), (30, 96, 34))
    body = shape(lambda d: (d.ellipse(box(28, 60, 228, 244), fill=255), d.ellipse(box(108, 44, 148, 86), fill=0)))
    fill(img, shading((92, 114), 150, [(0, (255, 128, 88)), (0.45, (232, 44, 44)), (1, (146, 12, 26))]), body)
    blush = shape(lambda d: d.ellipse(box(96, 130, 250, 280), fill=255)).filter(ImageFilter.GaussianBlur(34 * SS))
    blush = Image.composite(blush, Image.new("L", SIZE, 0), body)
    tint = Image.new("RGBA", SIZE, (222, 204, 88, 255))
    tint.putalpha(blush.point(lambda value: value * 45 // 255))
    img.alpha_composite(clip(tint, body))
    glow(img, SHINE, 7, lambda d, c: d.ellipse(box(66, 92, 126, 124), fill=c), 170, body)
    glow(img, SHINE, 3, lambda d, c: d.ellipse(box(150, 84, 166, 96), fill=c), 150, body)
    return img


def berry():
    img = blank()
    stick(img, (128, 66), (128, 26), 15, (74, 152, 56))
    body = rounded(shape(lambda d: (d.ellipse(box(44, 48, 212, 216), fill=255), d.polygon([pt(50, 150), pt(206, 150), pt(128, 246)], fill=255))), 7)
    fill(img, shading((96, 106), 140, [(0, (255, 112, 108)), (0.5, (226, 30, 46)), (1, (146, 8, 24))]), body)
    inner = body.filter(ImageFilter.GaussianBlur(16 * SS)).point(lambda value: 255 if value > 250 else 0)
    seeds = blank()
    for row, y in enumerate((100, 126, 152, 178, 202)):
        for x in range(54 + (row % 2) * 13, 220, 26):
            if inside(inner, x, y + 5) and inside(inner, x, y - 7):
                draw = ImageDraw.Draw(seeds)
                draw.ellipse(box(x - 4.5, y - 6.5, x + 4.5, y + 6.5), fill=(255, 230, 122, 255))
                draw.ellipse(box(x - 4.5, y - 6.5, x + 4.5, y - 1), fill=(214, 160, 40, 255))
    img.alpha_composite(seeds)
    glow(img, SHINE, 7, lambda d, c: d.ellipse(box(70, 96, 112, 120), fill=c), 130, body)
    for angle in (18, 58, 122, 162):
        leaf(img, (128, 64), 66, 26, angle, ((118, 208, 90), (36, 126, 44)), (30, 96, 34))
    for angle in (-38, -142):
        leaf(img, (128, 64), 46, 22, angle, ((118, 208, 90), (36, 126, 44)), (30, 96, 34))
    return img


def banana():
    img = blank()
    cx, cy, radius, a0, a1 = 128, 22, 120, 26, 154
    outer, inner = [], []
    for step in range(81):
        turn, u = math.radians(a0 + (a1 - a0) * step / 80), step / 80
        thick = 68 * math.sin(math.pi * u) ** 0.5
        base = (cx + radius * math.cos(turn), cy + radius * math.sin(turn))
        way = (math.cos(turn), math.sin(turn))
        outer.append((base[0] + way[0] * thick / 2, base[1] + way[1] * thick / 2))
        inner.append((base[0] - way[0] * thick / 2, base[1] - way[1] * thick / 2))
    mask = shape(lambda d: d.polygon([pt(x, y) for x, y in outer + inner[::-1]], fill=255))
    fill(img, shading((128, 112), 150, [(0, (255, 238, 104)), (0.55, (250, 192, 30)), (1, (206, 134, 0))]), mask)
    ridge, shine = blank(), blank()
    for step in range(0, 81):
        turn = math.radians(a0 + (a1 - a0) * step / 80)
        base = (cx + radius * math.cos(turn), cy + radius * math.sin(turn))
        way = (math.cos(turn), math.sin(turn))
        if step % 2 == 0:
            for offset in (-11, 11):
                ImageDraw.Draw(ridge).ellipse(pt(base[0] - way[0] * offset - 2.2, base[1] - way[1] * offset - 2.2) + pt(base[0] - way[0] * offset + 2.2, base[1] - way[1] * offset + 2.2), fill=(198, 136, 0, 120))
        if 14 <= step <= 66 and step % 2 == 0:
            ImageDraw.Draw(shine).ellipse(pt(base[0] - way[0] * 20 - 5, base[1] - way[1] * 20 - 5) + pt(base[0] - way[0] * 20 + 5, base[1] - way[1] * 20 + 5), fill=SHINE + (190,))
    img.alpha_composite(clip(ridge.filter(ImageFilter.GaussianBlur(2.2 * SS)), mask))
    img.alpha_composite(clip(shine.filter(ImageFilter.GaussianBlur(4 * SS)), mask))
    tips = shape(lambda d: (d.ellipse(box(outer[0][0] - 9, outer[0][1] - 9, outer[0][0] + 9, outer[0][1] + 9), fill=255),
                            d.ellipse(box(outer[-1][0] - 9, outer[-1][1] - 9, outer[-1][0] + 9, outer[-1][1] + 9), fill=255)))
    fill(img, (96, 58, 28), tips)
    return img


def grapes():
    img = blank()
    stick(img, (128, 104), (128, 34), 13, (98, 62, 30))
    leaf(img, (130, 48), 74, 38, -16, ((112, 202, 86), (40, 126, 46)), (30, 96, 34))
    for row in (((70, 108), (128, 100), (186, 108)), ((99, 154), (157, 154)), ((128, 200),)):
        for cx, cy in row:
            ball = shape(lambda d, cx=cx, cy=cy: d.ellipse(box(cx - 32, cy - 32, cx + 32, cy + 32), fill=255))
            shadow = ball.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(5 * SS))
            img.alpha_composite(clip(Image.new("RGBA", SIZE, (40, 8, 60, 255)), shadow.point(lambda value: value * 2 // 3)))
            fill(img, shading((cx - 10, cy - 12), 44, [(0, (204, 142, 244)), (0.5, (134, 70, 202)), (1, (74, 24, 136))]), ball)
            glow(img, SHINE, 3.5, lambda d, c, cx=cx, cy=cy: d.ellipse(box(cx - 20, cy - 23, cx - 6, cy - 13), fill=c), 190, ball)
    return img


def melon():
    img = blank()
    cx, cy = 128, 74
    for radius, color in ((104, (34, 128, 54)), (96, (96, 194, 100)), (90, (243, 248, 232))):
        fill(img, color, shape(lambda d, r=radius: d.pieslice(box(cx - r, cy - r, cx + r, cy + r), 0, 180, fill=255)))
    flesh = shape(lambda d: d.pieslice(box(cx - 82, cy - 82, cx + 82, cy + 82), 0, 180, fill=255))
    fill(img, shading((cx, cy + 46), 84, [(0, (255, 104, 104)), (0.6, (236, 40, 58)), (1, (190, 16, 38))]), flesh)
    seeds = blank()
    for distance, angles in ((42, (40, 90, 140)), (66, (20, 63, 117, 160))):
        for angle in angles:
            turn = math.radians(angle)
            x, y = cx + distance * math.cos(turn), cy + distance * math.sin(turn)
            seed = shape(lambda d: d.ellipse(box(x - 4.5, y - 7, x + 4.5, y + 7), fill=255)).rotate(90 - angle, resample=Image.BICUBIC, center=pt(x, y))
            seeds.alpha_composite(clip(Image.new("RGBA", SIZE, (30, 22, 22, 255)), seed))
    img.alpha_composite(clip(seeds, flesh))
    glow(img, SHINE, 5, lambda d, c: d.line([pt(58, cy + 12), pt(198, cy + 12)], fill=c, width=7 * SS), 120, flesh)
    return img


def cognac():
    img = blank()
    body = shape(lambda d: (d.rounded_rectangle(box(72, 112, 184, 240), radius=22 * SS, fill=255),
                            d.polygon([pt(72, 150), pt(184, 150), pt(152, 96), pt(104, 96)], fill=255),
                            d.rounded_rectangle(box(106, 40, 150, 112), radius=8 * SS, fill=255)))
    fill(img, shading((72, 0), 112, [(0, (134, 66, 24)), (0.3, (88, 36, 12)), (1, (46, 14, 4))], direction=(1, 0)), body)
    glow(img, SHINE, 6, lambda d, c: d.rounded_rectangle(box(88, 118, 102, 232), radius=6 * SS, fill=c), 130, body)
    glow(img, SHINE, 2.5, lambda d, c: d.rectangle(box(112, 50, 119, 100), fill=c), 110, body)
    img.alpha_composite(_label())
    cap = shape(lambda d: d.rounded_rectangle(box(102, 28, 154, 62), radius=7 * SS, fill=255))
    fill(img, shading((102, 0), 52, [(0, (250, 222, 134)), (0.5, (214, 166, 66)), (1, (150, 100, 30))], direction=(1, 0)), cap)
    fill(img, (40, 26, 12), shape(lambda d: d.rectangle(box(102, 54, 154, 62), fill=255)))
    fill(img, (206, 164, 72), shape(lambda d: d.rounded_rectangle(box(106, 64, 150, 78), radius=5 * SS, fill=255)))
    return img


def _label():
    layer = blank()
    ImageDraw.Draw(layer).rounded_rectangle(box(82, 150, 174, 212), radius=7 * SS, fill=(246, 234, 208, 255), outline=(176, 134, 56, 255), width=2 * SS)
    text(layer, "XO", (128, 176), 46, (92, 24, 8), FONT_TITLE)
    text(layer, "COGNAC", (128, 201), 12, (150, 102, 40), FONT_TEXT)
    return layer


def halo():
    """灯泡的光晕：中心亮、边缘透明，在画布里用加色混合叠出发光。"""
    yy, xx = np.mgrid[0:SIZE[1], 0:SIZE[0]]
    distance = np.hypot(xx - 128 * SS, yy - 128 * SS) / (128 * SS)
    inner, outer = (255, 246, 210), (255, 196, 84)
    rgb = np.stack([np.interp(distance, [0, 1], [inner[i], outer[i]]) for i in range(3)], axis=-1)
    alpha = np.clip(1 - distance, 0, 1) ** 1.7 * 255
    return Image.fromarray(np.dstack([np.clip(rgb + 0.5, 0, 255), alpha]).astype(np.uint8), "RGBA")


def sheet(images):
    cell, gap, rows = 150, 18, (len(images) + 2) // 3
    board = Image.new("RGB", (gap + 3 * (cell + gap), gap + rows * (cell + gap)), (24, 18, 20))
    for index, image in enumerate(images.values()):
        small = image.resize((cell, cell), Image.LANCZOS)
        tile = Image.new("RGB", (cell, cell), (246, 238, 219))
        tile.paste(small, (0, 0), small)
        board.paste(tile, (gap + (index % 3) * (cell + gap), gap + (index // 3) * (cell + gap)))
    return board


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    images = {}
    for name, draw in (("xo", cognac), ("melon", melon), ("grape", grapes), ("banana", banana), ("apple", apple), ("berry", berry), ("glow", halo)):
        images[name] = draw().resize((N, N), Image.LANCZOS)
        images[name].save(OUT / f"sym_{name}.png", optimize=True)
    SHEET.parent.mkdir(parents=True, exist_ok=True)
    sheet(images).save(SHEET)
    print("SYMBOLS_OK", " ".join(f"{name}:{(OUT / f'sym_{name}.png').stat().st_size}" for name in images))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
