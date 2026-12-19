import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MOD = ROOT / "mods" / "challenge_pact"
KEYS = {"pact_sign", "pact_panel", "pact_void_confirm", "pact_widget"}
OPS = {"has", "not", "eq", "ne", "gte", "lte"}


def walk(node, visit):
    if isinstance(node, list):
        for item in node:
            walk(item, visit)
        return
    if not isinstance(node, dict):
        return
    visit(node)
    walk(node.get("children", []), visit)
    for tab in node.get("tabs", []):
        visit(tab)
        walk(tab.get("children", []), visit)
    walk(node.get("template", []), visit)


def placeholders(text):
    return len(set(re.findall(r"\{\d\}", text)))


def counted(node):
    if isinstance(node, list):
        return sum(counted(item) for item in node)
    if not isinstance(node, dict):
        return 0
    total = 1
    for child in node.get("children", []):
        total += counted(child)
    for tab in node.get("tabs", []):
        total += counted(tab.get("children", []))
    template = node.get("template", [])
    total += counted(template) * node.get("maxRows", 1) if template else 0
    return total


def max_depth(node, depth=1):
    if isinstance(node, list):
        return max((max_depth(item, depth) for item in node), default=depth)
    if not isinstance(node, dict):
        return depth
    best = depth
    for child in node.get("children", []):
        best = max(best, max_depth(child, depth + 1))
    for tab in node.get("tabs", []):
        best = max(best, max_depth(tab.get("children", []), depth + 1))
    if node.get("template"):
        best = max(best, max_depth(node["template"], depth + 1))
    return best


def check(fail, windows):
    by_key = {window["key"]: window for window in windows}
    if set(by_key) != KEYS:
        fail(f"窗口的键是 {sorted(by_key)}")
        return
    if by_key["pact_panel"].get("gameEntry") is not True:
        fail("pact_panel 没有 gameEntry")
    for key in KEYS - {"pact_panel"}:
        if by_key[key].get("gameEntry") or by_key[key].get("menuEntry"):
            fail(f"{key} 不该有 gameEntry 或 menuEntry")

    source = (MOD / "scripts" / "pact" / "contracts.lua").read_text(encoding="utf-8-sig")
    rules = re.findall(r'\{ "([a-z_]+)", "([a-z]+)", (\d), "(?:eod|instant)"', source)
    grouped = []
    for key, cat, val in rules:
        if not grouped or grouped[-1][0] != cat:
            grouped.append((cat, []))
        grouped[-1][1].append((key, cat, val))
    expected_rules = [item for _, items in grouped for item in sorted(items, key=lambda r: int(r[2]))]
    expected_order = [key for key, _, _ in expected_rules]
    diff = {key: int(value) for key, _, value in rules}

    conditions, texts, picks, lists = [], [], [], {}

    def visit(node):
        kind = node.get("type")
        for field in ("visibleIf", "enabledIf"):
            if field in node:
                conditions.append(node[field])
        if kind == "badge" or kind == "button" or (kind == "text" and "text" in node):
            texts.append(node["text"])
        if kind == "text" and "text" in node and "args" in node:
            if max(placeholders(node["text"]["zh"]), placeholders(node["text"]["en"])) > len(node["args"]):
                fail(f"填空位数超过 args：{node['text']['zh']}")
        if kind == "button" and node.get("id", "").startswith("pick_"):
            picks.append(node["id"][5:])
        if kind == "list":
            lists[node.get("name")] = node

    for window in windows:
        walk(window["root"], visit)
        for tab in window["root"].get("tabs", []):
            texts.append(tab.get("title", {}))

    for condition in conditions:
        op = condition.get("op")
        if op not in OPS:
            fail(f"条件的 op 不合法：{condition}")
        elif op in ("has", "not"):
            if "value" in condition:
                fail(f"has/not 不该带 value：{condition}")
        elif not isinstance(condition.get("value"), int):
            fail(f"条件缺整数 value：{condition}")

    for text in texts:
        if not isinstance(text, dict) or set(text) != {"zh", "en"}:
            fail(f"文字不是中英各一份：{text}")
        elif placeholders(text["zh"]) != placeholders(text["en"]):
            fail(f"中英填空位数不等：{text['zh']}")

    if picks != expected_order:
        fail(f"pick_ 按钮的顺序未按类内难度升序：{picks}")
    check_sign(fail, by_key["pact_sign"], rules, expected_rules)

    panel_tabs = by_key["pact_panel"]["root"]["children"][0]
    if panel_tabs.get("type") != "tabs" or [t["title"]["zh"] for t in panel_tabs["tabs"]] != ["契约", "忌口速查", "契约日志"]:
        fail("pact_panel 应是「契约」「忌口速查」「契约日志」三个页签")

    for name, rows in (("log", 10), ("banned", 15), ("allowed", 15)):
        if lists.get(name, {}).get("maxRows") != rows:
            fail(f"list {name} 的 maxRows 应为 {rows}")
    log_slots = []
    walk(lists.get("log", {}).get("template", []), lambda node: log_slots.append(node) if node.get("type") == "itemSlot" else None)
    if log_slots:
        fail("list log 的模板不应包含 itemSlot")
    for window in windows:
        if counted(window["root"]) > (40 if window.get("mode") == "widget" else 300):
            fail(f"{window['key']} 算上列表的每一行有 {counted(window['root'])} 个组件，超了")
        if max_depth(window["root"]) > 10:
            fail(f"{window['key']} 嵌套层数 {max_depth(window['root'])} 超过 10 层")
        btn_count = [0]
        walk(window["root"], lambda node: btn_count.__setitem__(0, btn_count[0] + 1) if node.get("type") == "button" else None)
        btn_limit = 6 if window.get("mode") == "widget" else 40
        if btn_count[0] > btn_limit:
            fail(f"{window['key']} 按钮数 {btn_count[0]} 超过 {btn_limit}")
    for name in ("banned", "allowed"):
        slots = []
        walk(lists.get(name, {}).get("template", []), lambda node: slots.append(node) if node.get("type") == "itemSlot" else None)
        bound = [(slot.get(field, {}).get("bind"), slot.get(field, {}).get("name")) for slot in slots for field in ("itemBind", "countBind")]
        if bound != [("row", "item"), ("row", "count"), ("row", "item2"), ("row", "count2")]:
            fail(f"list {name} 的模板不是两个带 itemBind/countBind 的 itemSlot：{bound}")


TONES = ("good", "muted", "warn", "bad")
CATS = {"diet": "忌口", "hand": "束手", "trip": "出行", "discipline": "清修"}
ITEMS = Path(r"E:\SteamLibrary\steamapps\common\Survival Log\Mods\_Guide\data\OfficialItems.json")


def check_sign(fail, sign, rules, expected_rules):
    if sign.get("size") != "xl" or not sign.get("theme") or not sign.get("palette"):
        fail("pact_sign 应使用 xl 宽度与 theme/palette")
        return
    tab = sign["root"]["children"][0]
    if tab.get("type") != "tabs" or [t["title"]["zh"] for t in tab["tabs"]] != ["选契约", "奖惩说明"]:
        fail("pact_sign 应是「选契约」「奖惩说明」两个页签")
        return
    page = tab["tabs"][0]["children"]
    if len(page) != 1 or page[0].get("type") != "row":
        fail("选契约页签里应是一个左右分栏 row")
        return
    split = page[0]["children"]
    if len(split) != 2 or split[0].get("basis") != "twoThirds" or split[1].get("basis") != "third":
        fail("选契约分栏应为 twoThirds 左栏 + third 右栏")
        return
    groups = split[0]["children"]
    if any(node.get("type") != "column" or len(node["children"]) != 2 or node["children"][1].get("type") != "grid" for node in groups):
        fail("每个分类应是一行标题加一个网格")
        return
    official = {item["id"] for item in json.loads(ITEMS.read_text(encoding="utf-8-sig"))["items"]}
    diff = {key: int(value) for key, _, value in rules}
    seen = []
    for group in groups:
        header_row, grid = group["children"]
        header = header_row["children"][0]
        for tile in grid["children"]:
            icon, pick_btn, sel_btn, badge = tile["children"]
            key = pick_btn["id"][5:]
            seen.append((key, header["text"]["zh"]))
            if sel_btn["id"] != "sel_" + key or sel_btn.get("tone") != "accent":
                fail(f"{key} 的选中态按钮不对：{sel_btn}")
            if pick_btn.get("basis") != "grow" or sel_btn.get("basis") != "grow" or not isinstance(pick_btn.get("tip"), dict):
                fail(f"{key} 的按钮没有撑满或没有悬停说明")
            if badge.get("tone") != TONES[diff[key] - 1]:
                fail(f"{key} 的难度标签颜色不对：{badge}")
            if icon.get("item") not in official or icon.get("size") != "s":
                fail(f"{key} 的图标不是官方物品的小图标：{icon}")
    if seen != [(key, CATS[cat]) for key, cat, _ in expected_rules]:
        fail(f"没有按类内难度从轻到重分组平铺：{seen}")
        return

    detail = split[1]["children"]
    hero, rule_box, divider, breach_box, exempt_box, defer_box, tip_box = detail
    hero_icons = [n for n in hero["children"] if n.get("type") == "icon"]
    if len(hero_icons) != 15 or any(n.get("size") != "m" for n in hero_icons):
        fail("右侧详情头图应包含 15 个中号图标")
    hero_titles = [n for n in hero["children"][-1]["children"] if n.get("type") == "text"]
    meta_badges = [n for n in hero["children"][-1]["children"][-1]["children"] if n.get("type") == "badge"]
    if len(hero_titles) != 15 or len(meta_badges) != 4:
        fail("右侧详情标题与难度徽章数量不对")
    if len(rule_box["children"]) != 15 or divider.get("type") != "divider":
        fail("右侧详情核心规矩框或分隔线结构不对")
    if breach_box["children"][0].get("type") != "badge" or len(breach_box["children"]) != 16:
        fail("算破戒区块应有徽章与 15 条说明")
    if exempt_box.get("visibleIf", {}).get("name") != "defer" or len(exempt_box["children"]) != 14:
        fail("不算数区块应按 defer==0 显示且包含 13 条说明")
    if defer_box.get("visibleIf", {}).get("name") != "defer" or len(defer_box["children"]) != 3:
        fail("可顺延区块应按 defer==1 显示且包含 2 条说明")
    if tip_box["children"][0].get("type") != "badge" or len(tip_box["children"]) != 16:
        fail("小提示区块应有徽章与 15 条说明")

    rules_tab = tab["tabs"][1]["children"]
    if len(rules_tab) != 3 or rules_tab[1].get("type") != "grid":
        fail("奖惩说明页签应是总览横幅 + 2×2 网格 + 毁约横幅")
        return
    grid_titles = [c["children"][0]["children"][0]["text"]["zh"] for c in rules_tab[1]["children"]]
    void_title = rules_tab[2]["children"][0]["children"][0]["text"]["zh"]
    if grid_titles != ["档位", "守约", "破戒", "难度"] or void_title != "毁约":
        fail(f"奖惩说明卡片标题不对：{grid_titles} + {void_title}")


def all_windows():
    merged = []
    for path in sorted((MOD / "data").glob("*.json")):
        merged += json.loads(path.read_text(encoding="utf-8-sig")).get("windows", [])
    return merged


def main():
    if not (MOD / "data" / "pact_windows.json").exists():
        print("WINDOWS_FAIL 找不到 pact_windows.json")
        return 1
    problems = []
    check(problems.append, all_windows())
    if problems:
        print("\n".join(f"WINDOWS_FAIL {problem}" for problem in problems))
        return 1
    print("WINDOWS_OK")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
