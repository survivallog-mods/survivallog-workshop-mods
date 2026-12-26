import io, os, sys
from PIL import Image, ImageDraw, ImageFont

base = sys.argv[1]
thumbs_dir, tsv_path = os.path.join(base, "thumbs"), os.path.join(base, "candidates.tsv")
tsv = {int(r[0]): r for r in (l.rstrip("\n").split("\t") for l in io.open(tsv_path, encoding="utf-8"))}
# (new no, old no or "K", chinese title)
CURATED = [
    ("A", 1, "复古铸铁机，雕花面板"),
    ("A", 8, "红金「Fortuna」古典水果机"),
    ("A", 10, "古董机，蓝漆机身、木侧板、雕花金属顶"),
    ("A", 18, "红色古董机，标着 25 美分"),
    ("A", 23, "木质小台古董机，出币口有一叠钞票"),
    ("B", 6, "卡通机，紫色机身，滚轮上是 7 和 BAR"),
    ("B", 5, "卡通机，红色，正面写着 Lucky Spin"),
    ("B", 12, "卡通机，黑色，简单"),
    ("B", 3, "现代赌场机，一红一绿两台"),
    ("B", 9, "现代机，机身是涂鸦彩绘"),
    ("B", 2, "粉色玩具风，最卡通"),
    ("K", "K", "Kenney 简模，橙黄色，CC0 不用署名"),
    ("C", 32, "做旧木质加金属，手绘风，最好看"),
    ("C", 33, "彩色经典机，顶上有一颗樱桃"),
    ("C", 29, "紫黄 Jackpot 多线机，彩色水果滚轮"),
    ("D", 38, "低模，深蓝配橙，干净"),
    ("D", 37, "锈蚀的废弃机，末日风"),
]
COLS, CW, CH, LABEL, GAP, BG = 3, 600, 338, 62, 12, (24, 26, 30)
f1 = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 21)
f2 = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 18)


def load(old):
    if old == "K":
        im = Image.open(os.path.join(base, "kenney", "sample.png")).convert("RGB")
        im = im.crop((455, 205, 675, 345))
    else:
        im = Image.open(os.path.join(thumbs_dir, "%02d.jpg" % old)).convert("RGB")
    w = CW
    h = int(im.height * w / im.width)
    im = im.resize((w, h), Image.LANCZOS)
    if h < CH:
        c = Image.new("RGB", (w, CH), (0, 0, 0))
        c.paste(im, (0, (CH - h) // 2))
        im = c
    return im.crop((0, 0, w, CH))


def sheet(items, out):
    nrows = (len(items) + COLS - 1) // COLS
    img = Image.new("RGB", (GAP + COLS * (CW + GAP), GAP + nrows * (CH + LABEL + GAP)), BG)
    d = ImageDraw.Draw(img)
    for k, (no, tier, old, title) in enumerate(items):
        r = tsv.get(old) if old != "K" else None
        x = GAP + (k % COLS) * (CW + GAP)
        y = GAP + (k // COLS) * (CH + LABEL + GAP)
        img.paste(load(old), (x, y))
        if r:
            meta = "%s · %s 面 · %s" % (r[3], format(int(r[4]), ","), "CC-BY" if r[5].startswith("CC Attribution") and len(r[5]) < 16 else "CC-BY-NC")
            url = r[6]
        else:
            meta, url = "Kenney · Mini Arcade 包 · CC0", "https://kenney.nl/assets/mini-arcade"
        d.text((x + 8, y + CH + 6), "%s  %s" % (no, title), fill=(255, 255, 255), font=f1)
        d.text((x + 8, y + CH + 34), meta, fill=(160, 200, 160), font=f2)
    img.save(out)
    print(out, img.size)


items = []
for n, (tier, old, title) in enumerate(CURATED, 1):
    items.append(("%02d" % n, tier, old, title))
sheet(items[:6], os.path.join(base, "shortlist_1_复古写实.png"))
sheet(items[6:12], os.path.join(base, "shortlist_2_卡通低模.png"))
sheet(items[12:], os.path.join(base, "shortlist_3_高模和限制授权.png"))
for n, (tier, old, title) in enumerate(CURATED, 1):
    r = tsv.get(old)
    pass  # print("%02d [%s] %s | %s | %s" % (n, tier, title, (r[3] + " | " + str(r[4]) + " | " + r[5] + " | " + r[2]) if r else "Kenney | https://kenney.nl/assets/mini-arcade", r[6] if r else ""))
