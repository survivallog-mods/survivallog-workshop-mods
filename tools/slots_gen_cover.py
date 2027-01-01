"""Synthesize Lucky Slots Workshop cover (1:1) and in-game detail preview (16:9) from Flow base renders."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
PROTO = ROOT / "docs" / "lucky_slots" / "prototype"
BASE_1X1 = PROTO / "cover_flow_1x1.png"
BASE_16X9 = PROTO / "cover_flow_16x9.png"
OUT_WORKSHOP = ROOT / "publish" / "lucky_slots" / "preview.jpg"
OUT_INGAME = ROOT / "mods" / "lucky_slots" / "preview.jpg"
FONTS = "C:/Windows/Fonts/"

SLATE = (18, 21, 24)
GOLD = (240, 176, 52)
WHITE = (255, 255, 255)
CREAM = (234, 230, 223)
DIVIDER = (110, 106, 99)
INK = (20, 20, 22)


def cjk(size, weight=700):
    font = ImageFont.truetype(FONTS + "NotoSansSC-VF.ttf", size)
    values = []
    for axis in font.get_variation_axes():
        name = axis["name"].decode() if isinstance(axis["name"], bytes) else axis["name"]
        values.append(weight if "Weight" in name else axis["default"])
    font.set_variation_by_axes(values)
    return font


def latin(size, black=True):
    return ImageFont.truetype(FONTS + ("ariblk.ttf" if black else "arialbd.ttf"), size)


def fit_cover(src_path, target_w, target_h):
    im = Image.open(src_path).convert("RGBA")
    sw, sh = im.size
    scale = max(target_w / sw, target_h / sh)
    nw, nh = round(sw * scale), round(sh * scale)
    im = im.resize((nw, nh), Image.LANCZOS)
    x0 = (nw - target_w) // 2
    y0 = (nh - target_h) // 2
    return im.crop((x0, y0, x0 + target_w, y0 + target_h))


def vertical_scrim(w, h, y_end, max_alpha):
    yy = np.linspace(0, 1, y_end, dtype=np.float32)[:, None]
    alpha_top = (1.0 - yy) ** 1.4 * max_alpha
    alpha = np.zeros((h, w), dtype=np.uint8)
    alpha[:y_end, :] = np.broadcast_to(alpha_top, (y_end, w)).astype(np.uint8)
    rgb = np.full((h, w, 3), SLATE, dtype=np.uint8)
    return Image.fromarray(np.dstack([rgb, alpha]), "RGBA")


def horizontal_scrim(w, h, x_solid, x_end, max_alpha):
    xs = np.arange(w, dtype=np.float32)
    t = np.clip((xs - x_solid) / max(1, x_end - x_solid), 0.0, 1.0)
    alpha_row = np.where(xs <= x_solid, max_alpha, ((1.0 - t) ** 1.3) * max_alpha)
    alpha = np.broadcast_to(alpha_row[None, :], (h, w)).astype(np.uint8)
    rgb = np.full((h, w, 3), SLATE, dtype=np.uint8)
    return Image.fromarray(np.dstack([rgb, alpha]), "RGBA")


def draw_shadow_text(canvas, xy, text, font, fill, shadow_alpha=175, blur=7, offset=(0, 4)):
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.text((xy[0] + offset[0], xy[1] + offset[1]), text, font=font, fill=(0, 0, 0, shadow_alpha))
    canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(blur)))
    ImageDraw.Draw(canvas).text(xy, text, font=font, fill=fill)


def draw_badge(canvas, x, y, brand_font, pill_font, pill_h, pad_x):
    draw = ImageDraw.Draw(canvas)
    brand = "SURVIVAL LOG · MOD"
    draw_shadow_text(canvas, (x, y), brand, brand_font, CREAM, shadow_alpha=150, blur=5, offset=(0, 2))
    bw = draw.textlength(brand, font=brand_font)
    px = x + bw + 20
    pw = draw.textlength("原生 MOD", font=pill_font) + pad_x * 2
    cy = y + brand_font.size * 0.55
    py0, py1 = cy - pill_h / 2, cy + pill_h / 2
    draw.rounded_rectangle((px, py0, px + pw, py1), radius=pill_h / 2, fill=GOLD + (255,))
    draw.text((px + pw / 2, cy), "原生 MOD", font=pill_font, fill=INK + (255,), anchor="mm")


def save_jpeg(canvas, out_path):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rgb = canvas.convert("RGB")
    for q in (92, 88, 84):
        rgb.save(out_path, "JPEG", quality=q, optimize=True, subsampling=0)
        if out_path.stat().st_size < 1024 * 1024:
            break
    print(f"SAVED {out_path} ({rgb.size[0]}x{rgb.size[1]}, {out_path.stat().st_size / 1024:.1f} KB)")


def build_workshop_cover():
    w, h = 1280, 1280
    canvas = fit_cover(BASE_1X1, w, h)
    canvas.alpha_composite(vertical_scrim(w, h, 460, 185))

    draw_badge(canvas, 72, 56, latin(28, black=True), cjk(24, 900), pill_h=40, pad_x=20)
    draw_shadow_text(canvas, (66, 104), "幸运老虎机", cjk(156, 900), WHITE, shadow_alpha=190, blur=9, offset=(0, 5))
    draw_shadow_text(canvas, (72, 288), "灾前超市里的彩蛋老虎机，中奖率 61%", cjk(46, 700), GOLD, shadow_alpha=175, blur=6, offset=(0, 3))

    highlights = (("01", "摇一次 $50"), ("02", "中奖率 61%"), ("03", "大奖 $1,000"))
    x, y = 74, 364
    num_font, txt_font = latin(34, black=True), cjk(34, 700)
    draw = ImageDraw.Draw(canvas)
    for idx, (num, label) in enumerate(highlights):
        draw_shadow_text(canvas, (x, y), num, num_font, GOLD, shadow_alpha=160, blur=5, offset=(0, 2))
        x += draw.textlength(num, font=num_font) + 12
        draw_shadow_text(canvas, (x, y - 2), label, txt_font, CREAM, shadow_alpha=160, blur=5, offset=(0, 2))
        x += draw.textlength(label, font=txt_font) + 28
        if idx < len(highlights) - 1:
            draw.line((x, y + 6, x, y + 38), fill=DIVIDER + (255,), width=3)
            x += 30
    assert x <= 1208, f"Workshop cover text overflow: {x}"
    save_jpeg(canvas, OUT_WORKSHOP)


def build_ingame_preview():
    w, h = 1280, 720
    canvas = fit_cover(BASE_16X9, w, h)
    canvas.alpha_composite(horizontal_scrim(w, h, 460, 740, 145))

    x_left = 96
    draw_badge(canvas, x_left, 116, latin(22, black=True), cjk(20, 900), pill_h=34, pad_x=16)
    draw_shadow_text(canvas, (x_left - 4, 162), "幸运老虎机", cjk(106, 900), WHITE, shadow_alpha=190, blur=8, offset=(0, 4))
    draw_shadow_text(canvas, (x_left, 294), "灾前超市彩蛋 · 中奖率 61%", cjk(34, 700), GOLD, shadow_alpha=170, blur=5, offset=(0, 3))

    draw = ImageDraw.Draw(canvas)
    draw.rectangle((x_left, 358, x_left + 420, 360), fill=GOLD + (140,))

    num_font, txt_font = latin(28, black=True), cjk(28, 700)
    bullets = (
        ("01", "摇一次 $50，新开局首把免费"),
        ("02", "三同必中，整体中奖率 61%"),
        ("03", "三个 XO 赢 $1,000 满屏大奖"),
    )
    for i, (num, label) in enumerate(bullets):
        y = 390 + i * 60
        draw_shadow_text(canvas, (x_left, y), num, num_font, GOLD, shadow_alpha=160, blur=4, offset=(0, 2))
        nw = draw.textlength(num, font=num_font)
        draw_shadow_text(canvas, (x_left + nw + 16, y - 2), label, txt_font, CREAM, shadow_alpha=160, blur=4, offset=(0, 2))
        end_x = x_left + nw + 16 + draw.textlength(label, font=txt_font)
        assert end_x <= 640, f"In-game bullet overflow: {end_x}"

    save_jpeg(canvas, OUT_INGAME)


def main():
    build_workshop_cover()
    build_ingame_preview()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
