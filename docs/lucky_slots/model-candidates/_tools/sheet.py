import io, os, sys
from PIL import Image, ImageDraw, ImageFont

thumbs_dir, tsv_path, out_prefix = sys.argv[1], sys.argv[2], sys.argv[3]
COLS, PER_SHEET, CW, CH, LABEL = 4, 16, 440, 248, 46
GAP, BG = 10, (24, 26, 30)
font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 17)
rows = [l.rstrip("\n").split("\t") for l in io.open(tsv_path, encoding="utf-8")]
LIC = {"CC Attribution": "CC-BY", "CC Attribution-NonCommercial": "CC-BY-NC", "CC Attribution-ShareAlike": "CC-BY-SA"}
for s in range(0, len(rows), PER_SHEET):
    chunk = rows[s:s + PER_SHEET]
    nrows = (len(chunk) + COLS - 1) // COLS
    W = GAP + COLS * (CW + GAP)
    H = GAP + nrows * (CH + LABEL + GAP)
    sheet = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(sheet)
    for k, r in enumerate(chunk):
        idx, uid, name, author, faces, lic = r[0], r[1], " ".join(r[2].split()), " ".join(r[3].split()), r[4], r[5]
        p = os.path.join(thumbs_dir, f"{int(idx):02d}.jpg")
        if not os.path.exists(p):
            continue
        im = Image.open(p).convert("RGB")
        im = im.resize((CW, int(im.height * CW / im.width)), Image.LANCZOS)
        if im.height < CH:
            canvas = Image.new("RGB", (CW, CH), (0, 0, 0)); canvas.paste(im, (0, (CH - im.height) // 2)); im = canvas
        im = im.crop((0, 0, CW, CH))
        x = GAP + (k % COLS) * (CW + GAP)
        y = GAP + (k // COLS) * (CH + LABEL + GAP)
        sheet.paste(im, (x, y))
        d.text((x + 6, y + CH + 4), f"#{idx}  {name[:40]}", fill=(255, 255, 255), font=font)
        d.text((x + 6, y + CH + 24), f"{author[:26]} | {int(faces):,} tris | {LIC.get(lic, lic)}", fill=(170, 190, 210), font=font)
    out = f"{out_prefix}_{s // PER_SHEET + 1}.png"
    sheet.save(out)
    print(out, sheet.size)
