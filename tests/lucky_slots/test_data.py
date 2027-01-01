import json
import sys
from pathlib import Path

from window_check import ICON_NAMES, check_backdrop, check_canvas, check_popup, check_texts, find, image_size, nodes, texts

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MOD = ROOT / "mods" / "lucky_slots"
OFFICIAL = Path(r"E:\SteamLibrary\steamapps\common\Survival Log\Mods\_Guide\data\OfficialItems.json")
SYMBOLS = [2915, 2539, 2551, 2125, 2127, 2533]
PAYS = [1000, 400, 300, 250, 150, 100]
ODDS = ["1.5%", "3.5%", "5.0%", "9.0%", "15%", "27%", "20%", "19%"]
WIN_PATHS = {"art", "msg", "prize", "free", "ready", "pending", "cash"}
FURNITURE = {
    "key": "slot_machine", "slot": "small",
    "name": {"zh": "幸运老虎机", "en": "Lucky Slot Machine"},
    "desc": {"zh": "灾前摆在特价超市里。摇一次 $50，三个图案相同中奖。",
             "en": "Stands in the pre-disaster discount mart. A spin costs $50; three of a kind wins."},
    "icon": "icons/slot_machine.png", "model": "models/slot_machine.glb", "price": 120,
    "light": {"preset": "table_lamp"}, "place": "discount_mart", "openWindow": "slot_machine",
}
MOD_INFO = {
    "format": 23, "api": 11, "id": "com.local.survivallog.lucky_slots", "version": "1.0.1",
    "name": {"zh": "幸运老虎机", "en": "Lucky Slots"}, "author": "Night", "tags": ["Balance", "Decoration"],
}
WORKSHOP_ITEM = "3863419151"
MOD_KEYS = set(MOD_INFO) | {"description", "workshopItem"}
DESC_WORDS = {
    "zh": ("扣主角的钱", "给主角钱", "玩家自制", "v1.2.24806"),
    "en": ("takes money", "gives money", "Fan-made", "v1.2.24806"),
}
WINDOW_KEYS = {"slot_machine", "slot_result", "slot_jackpot", "slot_paytable"}
MAIN_WINDOW = {"gameEntry": True, "script": "slot_machine", "size": "m",
               "ambience": {"preset": "glow", "color": "gold"}}
MAIN_CANVAS = {"type": "canvas", "id": "machine", "w": 640, "h": 230, "display": "full",
               "bind": "win", "name": "art", "maxOps": 96}
PRIZE_CANVAS = {"type": "canvas", "id": "prizes", "w": 640, "h": 462, "display": "full"}
MSG = {"bind": "win", "name": "msg", "op": "eq"}
PRIZE_ARGS = [{"bind": "win", "name": "prize"}]
FREE_HAS = {"bind": "win", "name": "free", "op": "has"}
FREE_NOT = {"bind": "win", "name": "free", "op": "not"}
READY = {"bind": "win", "name": "ready", "op": "has"}
AFTER_DISASTER = {"bind": "phase", "op": "eq", "value": 1}
LUA_CHARS = set("abcdefghijklmnopqrstuvwxyz0123456789_")


def load(path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def blocks(fail):
    merged = {}
    for path in sorted((MOD / "data").glob("*.json")):
        data = load(path)
        if data is None:
            fail(f"{path.name} 不是合法 JSON")
            continue
        for name, entries in data.items():
            merged[name] = merged.get(name, []) + entries
    return merged


def check_mod(fail):
    path = MOD / "mod.json"
    mod = load(path)
    if mod is None:
        fail("mod.json 不存在" if not path.is_file() else "mod.json 不是合法 JSON")
        return
    if set(mod) != MOD_KEYS:
        fail(f"mod.json 的键不对：多了 {sorted(set(mod) - MOD_KEYS)}，少了 {sorted(MOD_KEYS - set(mod))}")
    for field, want in MOD_INFO.items():
        if mod.get(field) != want:
            fail(f"mod.json 的 {field} 是 {mod.get(field)!r}")
    if mod.get("workshopItem") != WORKSHOP_ITEM:
        fail(f"mod.json 的 workshopItem 是 {mod.get('workshopItem')!r}，应该是 {WORKSHOP_ITEM}")
    for lang, words in DESC_WORDS.items():
        desc = mod.get("description", {}).get(lang, "")
        if len(desc) > 1000:
            fail(f"简介的 {lang} 有 {len(desc)} 字，超过 1000")
        for word in words:
            if word not in desc:
                fail(f"简介的 {lang} 没写「{word}」")


def check_main(fail, window):
    for field, want in MAIN_WINDOW.items():
        if window.get(field) != want:
            fail(f"slot_machine 的 {field} 是 {window.get(field)!r}")
    if "hotkey" in window:
        fail("slot_machine 不该写 hotkey")
    tree = list(nodes(window["root"]))
    paths = {node.get("name") for node in tree if node.get("bind") == "win"}
    if paths != WIN_PATHS:
        fail(f"窗口数据的路径不对：多了 {sorted(paths - WIN_PATHS)}，少了 {sorted(WIN_PATHS - paths)}")
    boards = find(tree, {"type": "canvas"})
    if len(boards) != 1:
        fail(f"窗口里有 {len(boards)} 块画布，应该是 1 块")
    else:
        check_canvas(fail, boards[0], MAIN_CANVAS, ICON_NAMES)
        for field in ("hit", "tip"):
            if field in boards[0]:
                fail(f"机台面板不该写 {field}：悬浮高亮框和悬浮提示都不要")
    for value in (3, 4, 5, 6, 7, 8):
        hint = {"type": "text", "style": "title", "align": "center", "visibleIf": dict(MSG, value=value)}
        if value in (3, 4, 7, 8):
            hint["args"] = PRIZE_ARGS
        if not find(tree, hint):
            fail(f"msg 是 {value} 时显示的那句提示不对")
    if find(tree, {"type": "text", "visibleIf": dict(MSG, value=0)}):
        fail("没提示时不该在窗口里留一句待机提示")
    card = {"type": "column", "bg": "card", "visibleIf": {"bind": "win", "name": "msg", "op": "has"}}
    if not find(tree, card):
        fail("结果卡片应该在没有提示时收起")
    claim = {"type": "button", "id": "claim", "action": {"do": "script"},
             "visibleIf": {"bind": "win", "name": "pending", "op": "has"}}
    if not find(tree, claim):
        fail("按钮 claim 不对")
    spins = []
    for node_id, free in (("spin_free", FREE_HAS), ("spin", FREE_NOT)):
        button = {"type": "button", "id": node_id, "action": {"do": "script"},
                  "visibleIf": free, "enabledIf": READY}
        spins += find(tree, button)
    if len(spins) != 2:
        fail("摇奖按钮不对")
    if not any(node.get("align") == "center" and all(spin in node.get("children", []) for spin in spins)
               for node in find(tree, {"type": "row"})):
        fail("两颗摇奖按钮没有放在同一行居中")
    prizes = {"type": "button", "id": "paytable", "text": {"zh": "?", "en": "?"},
              "action": {"do": "openWindow", "window": "slot_paytable"}}
    prize_nodes = find(tree, prizes)
    if not prize_nodes:
        fail("奖励一览应该是一颗问号按钮")
    if find(tree, {"type": "text", "args": [{"bind": "money"}]}):
        fail("现金那一行不该再读官方数据源：要由脚本控制什么时候显示退回的钱")
    cash_nodes = find(tree, {"type": "text", "args": [{"bind": "win", "name": "cash"}]})
    if not cash_nodes:
        fail("没有显示现金的那句")
    footer_ok = False
    for row in find(tree, {"type": "row"}):
        parts = row.get("children", [])
        if len(parts) != 3 or tree.index(row) <= tree.index(boards[0]):
            continue
        left, mid, right = parts
        right_kids = right.get("children", [])
        sp = next((i for i, k in enumerate(right_kids) if k.get("type") == "spacer"), None)
        pq = next((i for i, k in enumerate(right_kids) if k in prize_nodes), None)
        if (left.get("type") == "row" and left.get("basis") == "grow"
                and any(n in left.get("children", []) for n in cash_nodes)
                and mid.get("type") == "row" and all(spin in mid.get("children", []) for spin in spins)
                and right.get("type") == "row" and right.get("basis") == "grow"
                and sp is not None and pq is not None and sp < pq):
            footer_ok = True
            break
    if not footer_ok:
        fail("底栏没有按左现金、中摇奖按钮、右问号按钮的三段居中排布")
    if not find(tree, {"visibleIf": AFTER_DISASTER}):
        fail("没有灾难之后停用的提示")


def check_paytable(fail, window):
    if window.get("menuEntry") is not True:
        fail("slot_paytable 没有 menuEntry")
    for field in ("script", "gameEntry"):
        if field in window:
            fail(f"slot_paytable 不该写 {field}")
    tree = list(nodes(window["root"]))
    if find(tree, {"type": "itemSlot"}) or find(tree, {"type": "image"}):
        fail("slot_paytable 该用画布表格，不该有物品格或 image")
    boards = find(tree, {"type": "canvas"})
    if len(boards) != 1:
        fail(f"slot_paytable 有 {len(boards)} 块画布，应该是 1 块")
        return
    check_canvas(fail, boards[0], PRIZE_CANVAS, ICON_NAMES - {"glow"})
    for lang in ("zh", "en"):
        words = texts(boards[0]["ops"], lang)
        for wanted in [f"{odds}" for odds in ODDS] + [f"${pay:,}" for pay in PAYS]:
            if wanted not in words:
                fail(f"奖励一览的 {lang} 没写 {wanted}")
        for key in ("61%", "20%"):
            if not any(key in line for line in words):
                fail(f"奖励一览的 {lang} 没写 {key}")
    official = {item["id"] for item in load(OFFICIAL)["items"]}
    if set(SYMBOLS) - official:
        fail(f"这些图案不是官方物品：{sorted(set(SYMBOLS) - official)}")


def check_windows(fail, windows):
    by_key = {window["key"]: window for window in windows}
    if by_key.keys() != WINDOW_KEYS:
        fail(f"窗口的键不对：多了 {sorted(set(by_key) - WINDOW_KEYS)}，少了 {sorted(WINDOW_KEYS - set(by_key))}")
        return
    for window in windows:
        tree = list(nodes(window["root"]))
        if find(tree, {"type": "image"}):
            fail(f"{window['key']} 用了 image")
        if len(find(tree, {"type": "canvas"})) > 2:
            fail(f"{window['key']} 的画布超过 2 块")
        for node in tree:
            if "text" not in node or "op" in node:
                continue
            text = node["text"]
            if not isinstance(text, dict) or not text.get("zh") or not text.get("en"):
                fail(f"{window['key']} 有一段文字缺中文或英文：{text!r}")
    check_main(fail, by_key["slot_machine"])
    check_popup(fail, by_key["slot_result"], False)
    check_popup(fail, by_key["slot_jackpot"], True)
    check_paytable(fail, by_key["slot_paytable"])

def check_furniture(fail, furniture):
    if len(furniture) != 1:
        fail(f"家具有 {len(furniture)} 件，应该是 1 件")
        return
    extra = set(furniture[0]) - FURNITURE.keys()
    if extra:
        fail(f"家具多了字段：{sorted(extra)}")
    for field, want in FURNITURE.items():
        if furniture[0].get(field) != want:
            fail(f"家具的 {field} 是 {furniture[0].get(field)!r}")


def check_files(fail):
    for path in sorted(MOD.rglob("*")):
        if not path.is_file():
            continue
        with path.open("rb") as handle:
            if handle.read(3) == b"\xef\xbb\xbf":
                fail(f"{path.relative_to(MOD).as_posix()} 带 BOM")
    for path in sorted((MOD / "scripts").rglob("*.lua")):
        if not set(path.stem) <= LUA_CHARS:
            fail(f"脚本文件名只能用小写字母、数字、下划线：{path.name}")
        if len(path.read_text(encoding="utf-8-sig").splitlines()) > 500:
            fail(f"{path.name} 超过 500 行")


def main():
    problems = []
    check_mod(problems.append)
    data = blocks(problems.append)
    check_windows(problems.append, data.get("windows", []))
    check_furniture(problems.append, data.get("furniture", []))
    check_texts(problems.append, data)
    check_backdrop(problems.append)
    check_files(problems.append)
    if problems:
        print("\n".join(problems))
        print(f"DATA_FAIL {len(problems)}")
        return 1
    print("DATA_OK")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
