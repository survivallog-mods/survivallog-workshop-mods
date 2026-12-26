"""画大奖弹窗的全屏背景：暖色暗底、从中心放射的金色光束和星星。输出 textures/jackpot_bg.jpg（2048 × 1152）。

python tools/slots_gen_backdrop.py
"""
import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parents[1] / "mods" / "lucky_slots" / "textures" / "jackpot_bg.jpg"
W, H = 2048, 1152
GOLD, PALE, WHITE = (255, 205, 100), (255, 240, 190), (255, 255, 255)


def glow():
    """中心一团暖光，往外散开。"""
    yy, xx = np.mgrid[0:H, 0:W]
    distance = np.clip(np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)) / 0.8, 0, 1)
    alpha = ((1 - distance) ** 1.6 * 170).astype(np.uint8)
    warm = np.full((H, W, 3), (255, 176, 70), dtype=np.uint8)
    return Image.fromarray(np.dstack([warm, alpha]), "RGBA")


def base():
    yy, xx = np.mgrid[0:H, 0:W]
    distance = np.clip(np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)), 0, 1)[..., None]
    inner, outer = np.array([150, 38, 50]), np.array([14, 5, 9])
    return Image.fromarray((inner + (outer - inner) * distance ** 0.8).astype(np.uint8)).convert("RGBA")


def rays():
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw, reach = ImageDraw.Draw(layer), math.hypot(W, H)
    for i in range(48):
        angle = math.radians(i * 7.5 + random.uniform(-2, 2))
        half = math.radians(random.uniform(1.6, 3.4))
        edges = [(W / 2 + reach * math.cos(angle + turn), H / 2 + reach * math.sin(angle + turn)) for turn in (-half, half)]
        draw.polygon([(W / 2, H / 2)] + edges, fill=GOLD + (random.randint(34, 76),))
    return layer.filter(ImageFilter.GaussianBlur(20))


def stars():
    halo, sparkle = Image.new("RGBA", (W, H), (0, 0, 0, 0)), Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for _ in range(150):
        x, y, r = random.uniform(0, W), random.uniform(0, H), random.uniform(3, 13)
        color = random.choice((PALE, GOLD, WHITE))
        ImageDraw.Draw(halo).ellipse((x - r * 2, y - r * 2, x + r * 2, y + r * 2), fill=color + (150,))
        points = [(x + r * math.cos(math.radians(k * 45 - 90)) * (1 if k % 2 == 0 else 0.28),
                   y + r * math.sin(math.radians(k * 45 - 90)) * (1 if k % 2 == 0 else 0.28)) for k in range(8)]
        ImageDraw.Draw(sparkle).polygon(points, fill=color + (255,))
    return halo.filter(ImageFilter.GaussianBlur(9)), sparkle


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    random.seed(20261225)
    image = base()
    image.alpha_composite(rays())
    image.alpha_composite(glow())
    halo, sparkle = stars()
    image.alpha_composite(halo)
    image.alpha_composite(sparkle)
    image.convert("RGB").save(OUT, "JPEG", quality=88, optimize=True)
    print("BACKDROP_OK", OUT.stat().st_size)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
