import struct
from pathlib import Path

MOD = Path(__file__).resolve().parents[2] / "mods" / "lucky_slots"
ICON_NAMES = {"xo", "melon", "grape", "banana", "apple", "berry", "glow"}
CANVAS_FIELDS = {"type", "id", "w", "h", "display", "icons", "ops"}
OP_FIELDS = {
    "rect": ({"x", "y", "w", "h"}, {"fill", "stroke", "lw", "r"}),
    "line": ({"x1", "y1", "x2", "y2", "stroke"}, {"lw", "dash", "alpha", "blend"}),
    "circle": ({"x", "y", "r"}, {"fill", "stroke", "lw"}),
    "arc": ({"x", "y", "r", "a0", "a1"}, {"fill", "stroke", "lw", "alpha", "blend"}),
    "tri": ({"x1", "y1", "x2", "y2", "x3", "y3"}, {"fill", "stroke", "alpha", "blend"}),
    "text": ({"x", "y", "text", "size", "fill"}, {"align", "bold"}),
    "icon": ({"x", "y", "w", "h", "icon"}, {"alpha", "rotation", "pivotX", "pivotY", "blend"}),
    "image": ({"x", "y", "w", "h", "image"}, {"frame", "alpha", "rotation", "pivotX", "pivotY", "blend"}),
}
COLORS = {"normal", "muted", "good", "warn", "bad", "accent", "card", "border"}
HEX = set("0123456789abcdefABCDEF")
TEXTS = {"slots_lose", "slots_pair"}
SYMBOL_ICONS = [f"icons/sym_{name}.png" for name in ("xo", "melon", "grape", "banana", "apple", "berry")]
BACKDROP = MOD / "textures" / "jackpot_bg.jpg"


def bilingual(value):
    return isinstance(value, dict) and set(value) == {"zh", "en"} and all(isinstance(v, str) and v for v in value.values())


def check_canvas(fail, node, expect, names):
    """expect 是这块画布除通用字段外必须写对的字段和取值。"""
    for field, want in expect.items():
        if node.get(field) != want:
            fail(f"画布 {node.get('id')} 的 {field} 是 {node.get(field)!r}")
    extra = {key for key in node if key == "tip"}
    if set(node) != CANVAS_FIELDS | set(expect) | extra:
        fail(f"画布 {node.get('id')} 的键不对：{sorted(node)}")
    if "tip" in node and not bilingual(node["tip"]):
        fail(f"画布 {node.get('id')} 的悬停说明缺中文或英文")
    check_icons(fail, node.get("icons", {}), names)
    check_ops(fail, node.get("ops"), node.get("id"))


def check_icons(fail, icons, names):
    if not isinstance(icons, dict) or set(icons) != names:
        fail(f"画布的图标表不对：{sorted(icons) if isinstance(icons, dict) else icons!r}")
        return
    for name, path in icons.items():
        file = MOD / path
        data = file.read_bytes() if file.is_file() else b""
        if path != f"icons/sym_{name}.png" or not data.startswith(b"\x89PNG\r\n\x1a\n"):
            fail(f"画布图标 {name} 的文件不对：{path}")
        elif len(data) < 24 or not image_size(data) or max(image_size(data)) > 1024 or len(data) > 512 * 1024:
            fail(f"画布图标 {name} 超过 1024 像素或 512 KB")


def check_ops(fail, ops, name=""):
    if not isinstance(ops, list) or not ops:
        fail(f"画布 {name} 没有绘图指令")
        return
    if len(ops) > 200:
        fail(f"画布 {name} 有 {len(ops)} 条指令，超过 200")
    for i, op in enumerate(ops):
        kind = op.get("op") if isinstance(op, dict) else None
        need, allowed = OP_FIELDS.get(kind, (set(), set()))
        if not need:
            fail(f"画布 {name} 的 ops[{i}] 的 op 不认识：{op!r}")
            continue
        keys = set(op) - {"op"}
        if need - keys:
            fail(f"画布 {name} 的 ops[{i}] 缺字段 {sorted(need - keys)}")
        extra = keys - need - allowed
        if extra or len(op) > 11:
            fail(f"画布 {name} 的 ops[{i}] 多了字段 {sorted(extra)} 或超过 11 个字段")
        for key in keys & (need | allowed):
            value = op[key]
            if key in ("fill", "stroke"):
                ok = isinstance(value, str) and (value in COLORS or len(value) == 7 and value[0] == "#" and set(value[1:]) <= HEX)
            elif key == "text":
                ok = (isinstance(value, str) and 0 < len(value) <= 64) or (bilingual(value) and all(len(v) <= 64 for v in value.values()))
            elif key in ("icon", "image"):
                ok = isinstance(value, str) and bool(value)
            elif key == "bold":
                ok = isinstance(value, bool)
            elif key == "align":
                ok = value in ("start", "center", "end")
            elif key == "blend":
                ok = value in ("normal", "add")
            elif key == "size":
                ok = type(value) is int and 8 <= value <= 64
            elif key == "lw":
                ok = type(value) in (int, float) and 0.5 <= value <= 16
            elif key == "alpha":
                ok = type(value) in (int, float) and 0 <= value <= 1
            else:
                ok = type(value) in (int, float)
            if not ok:
                fail(f"画布 {name} 的 ops[{i}] 的 {key} 不合格：{value!r}")

def nodes(value):
    if isinstance(value, dict):
        yield value
        for item in value.values():
            yield from nodes(item)
    elif isinstance(value, list):
        for item in value:
            yield from nodes(item)


def find(tree, want):
    return [node for node in tree if all(node.get(field) == value for field, value in want.items())]


def image_size(data):
    """PNG 或 JPEG 的宽高；认不出来返回 None。"""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack_from(">II", data, 16)
    if not data.startswith(b"\xff\xd8"):
        return None
    offset = 2
    while offset + 9 <= len(data):
        if data[offset] != 0xFF:
            return None
        marker, length = data[offset + 1], struct.unpack_from(">H", data, offset + 2)[0]
        if marker in {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}:
            height, width = struct.unpack_from(">HH", data, offset + 5)
            return width, height
        offset += 2 + length
    return None


def texts(ops, lang):
    """把文字指令按某种语言读出来；只写了一种语言的文字两种语言都算。"""
    return [op["text"] if isinstance(op["text"], str) else op["text"][lang]
            for op in ops if isinstance(op, dict) and op.get("op") == "text" and isinstance(op.get("text"), (str, dict))]


def check_popup(fail, window, jackpot):
    want = {"size": "s"}
    if jackpot:
        want.update(script="slot_prize", backdrop="textures/jackpot_bg.jpg", ambience={"preset": "rays", "color": "gold"})
    for field, value in want.items():
        if window.get(field) != value:
            fail(f"{window['key']} 的 {field} 是 {window.get(field)!r}")
    for field in ("menuEntry", "gameEntry") + (() if jackpot else ("script", "backdrop")):
        if field in window:
            fail(f"{window['key']} 不该写 {field}")
    tree = list(nodes(window["root"]))
    paths = {node.get("name") for node in tree if node.get("bind") == "win"}
    if paths != {"prize"} | (set() if jackpot else {"sym"}):
        fail(f"{window['key']} 的路径不对：{sorted(paths)}")
    if not find(tree, {"type": "button", "id": "ok", "action": {"do": "close"}}):
        fail(f"{window['key']} 没有关闭按钮")
    icons = [node.get("icon") for node in find(tree, {"type": "icon"})]
    if jackpot and icons != ["icons/sym_xo.png"] * 3:
        fail(f"slot_jackpot 的图案不对：{icons}")
    if not jackpot:
        if sorted(icons) != sorted(SYMBOL_ICONS * 3):
            fail(f"slot_result 的图案不对：{icons}")
        for i in range(1, 7):
            if not find(tree, {"type": "text", "visibleIf": {"bind": "win", "name": "sym", "op": "eq", "value": i}}):
                fail(f"slot_result 没有第 {i} 种图案的名字")
            if not find(tree, {"type": "row", "visibleIf": {"bind": "win", "name": "sym", "op": "eq", "value": i}}):
                fail(f"slot_result 没有第 {i} 种图案的图标行")


def check_texts(fail, data):
    rows = data.get("texts", [])
    if {row.get("key") for row in rows} != TEXTS:
        fail(f"文案块的 key 不对：{[row.get('key') for row in rows]}")
    for row in rows:
        text = row.get("text")
        if not isinstance(text, dict) or not text.get("zh") or not text.get("en"):
            fail(f"文案 {row.get('key')} 缺中文或英文")


def check_backdrop(fail):
    file = MOD / "textures" / "jackpot_bg.jpg"
    data = file.read_bytes() if file.is_file() else b""
    size = image_size(data)
    if size is None:
        fail("textures/jackpot_bg.jpg 不存在或不是 PNG / JPEG")
    elif max(size) > 2048 or len(data) > 4 * 1024 * 1024:
        fail(f"jackpot_bg.jpg 是 {size[0]}×{size[1]}、{len(data)} 字节，超过 2048 像素或 4 MB")
