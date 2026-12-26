import io, os, sys
from PIL import Image, ImageDraw, ImageFont

base = sys.argv[1]
tsv = {int(r[0]): r for r in (l.rstrip("\n").split("\t") for l in io.open(os.path.join(base, "candidates.tsv"), encoding="utf-8"))}
FINAL = [
    (1, "复古铸铁机，雕花面板"),
    (8, "红金「Fortuna」古典水果机"),
    (10, "古董机，蓝漆机身、木侧板、雕花金属顶"),
    (18, "红色古董机，标着 25 美分"),
    (23, "木质小台古董机，出币口放着一叠钞票"),
    (39, "深色复古机，银色滚轮，侧面拉杆"),
    (6, "卡通机，紫色机身，滚轮上是 7 和 BAR"),
    (5, "卡通机，红色，正面写着 Lucky Spin"),
    (12, "卡通机，黑色，简单"),
    (3, "现代赌场机，一红一绿两台"),
    (9, "现代机，机身是涂鸦彩绘"),
    (2, "粉色玩具风，最卡通"),
    ("K", "Kenney 简模，橙黄色，不用署名"),
]
COLS, CW, CH, LABEL, GAP, BG = 3, 600, 338, 62, 12, (24, 26, 30)
f1 = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 21)
f2 = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 18)
LIC = {"CC Attribution": "CC-BY", "CC Attribution-ShareAlike": "CC-BY-SA"}


def load(old):
    if old == "K":
        return Image.open(os.path.join(base, "kenney", "sample.png")).convert("RGB").crop((455, 205, 675, 345)).resize((CW, CH), Image.LANCZOS)
    im = Image.open(os.path.join(base, "thumbs", "%02d.jpg" % old)).convert("RGB")
    w = CW
    h = int(im.height * w / im.width)
    im = im.resize((w, h), Image.LANCZOS)
    if h < CH:
        c = Image.new("RGB", (w, CH), (0, 0, 0))
        c.paste(im, (0, (CH - h) // 2))
        im = c
    return im.crop((0, 0, w, CH))


def sheet(items, out):
    n = (len(items) + COLS - 1) // COLS
    img = Image.new("RGB", (GAP + COLS * (CW + GAP), GAP + n * (CH + LABEL + GAP)), BG)
    d = ImageDraw.Draw(img)
    for k, (no, old, title) in enumerate(items):
        r = tsv.get(old)
        x, y = GAP + (k % COLS) * (CW + GAP), GAP + (k // COLS) * (CH + LABEL + GAP)
        img.paste(load(old), (x, y))
        if r:
            meta = "%s · %s 面 · %s" % (r[3], format(int(r[4]), ","), LIC.get(r[5], r[5]))
        else:
            meta = "Kenney · Mini Arcade 包 · CC0"
        d.text((x + 8, y + CH + 6), "%02d  %s" % (no, title), fill=(255, 255, 255), font=f1)
        d.text((x + 8, y + CH + 34), meta, fill=(160, 200, 160), font=f2)
    img.save(out)
    print(out, img.size)


items = [(no, old, title) for no, (old, title) in enumerate(FINAL, 1)]
sheet(items[:6], os.path.join(base, "可用_1_复古写实.png"))
sheet(items[6:], os.path.join(base, "可用_2_卡通低模.png"))
for no, (old, title) in enumerate(FINAL, 1):
    r = tsv.get(old)
    io.open(os.path.join(base, "final_list.txt"), "a", encoding="utf-8", newline="\n").write(
        ("%02d\t%s\t%s\n" % (no, title, (r[2] + "\t" + r[3] + "\t" + str(r[4]) + "\t" + LIC.get(r[5], r[5]) + "\t" + r[1]) if r else "Gambling Machine (Kenney Mini Arcade)\tKenney\t-\tCC0\thttps://kenney.nl/assets/mini-arcade")))
