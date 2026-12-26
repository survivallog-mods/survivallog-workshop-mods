import io, os, sys
from PIL import Image, ImageDraw, ImageFont

base = sys.argv[1]
tsv = {int(r[0]): r for r in (l.rstrip("\n").split("\t") for l in io.open(os.path.join(base, "candidates.tsv"), encoding="utf-8"))}
ids = [int(x) for x in sys.argv[2].split(",")]
COLS, CW, CH, LABEL, GAP, BG = 4, 440, 248, 46, 10, (24, 26, 30)
f1 = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 17)
nrows = (len(ids) + COLS - 1) // COLS
img = Image.new("RGB", (GAP + COLS * (CW + GAP), GAP + nrows * (CH + LABEL + GAP)), BG)
d = ImageDraw.Draw(img)
for k, i in enumerate(ids):
    r = tsv.get(i)
    p = os.path.join(base, "thumbs", "%02d.jpg" % i)
    if not r or not os.path.exists(p):
        continue
    im = Image.open(p).convert("RGB")
    im = im.resize((CW, int(im.height * CW / im.width)), Image.LANCZOS)
    if im.height < CH:
        c = Image.new("RGB", (CW, CH), (0, 0, 0)); c.paste(im, (0, (CH - im.height) // 2)); im = c
    x, y = GAP + (k % COLS) * (CW + GAP), GAP + (k // COLS) * (CH + LABEL + GAP)
    img.paste(im.crop((0, 0, CW, CH)), (x, y))
    d.text((x + 6, y + CH + 4), "#%d  %s" % (i, r[2][:40]), fill=(255, 255, 255), font=f1)
    d.text((x + 6, y + CH + 24), "%s | %s tris | %s" % (r[3][:22], format(int(r[4]), ","), r[5].replace("CC Attribution", "CC-BY")), fill=(170, 190, 210), font=f1)
out = os.path.join(base, "extra.png")
img.save(out); print(out, img.size)
