import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MOD = ROOT / "mods" / "challenge_pact"
TAGS = {"Food", "Cooking", "Crafting", "Balance", "Difficulty", "Decoration", "Quality of Life"}
UP = [1, 2, 4, 8] + [15] * 30
DOWN = [1, 2, 4, 8, 16] + [20] * 6
POTION = ((5, 5), (10, 10), (10, 10, 10), (15, 15, 15, 5), (15, 15, 15, 10))
DIMS = ("morale", "stamina", "satiety", "vitality")
DIFFS = (0.5, 1, 1.5, 2)
WARD = {
    1: {"consume": {"morale": -0.1}},
    2: {"consume": {"morale": -0.1, "stamina": -0.1}},
    3: {"consume": {"morale": -0.15, "stamina": -0.15}, "moveSpeed": 0.1},
    4: {"consume": {"morale": -0.2, "stamina": -0.2}, "moveSpeed": 0.15},
    5: {"consume": {"morale": -0.25, "stamina": -0.25, "satiety": -0.1}, "moveSpeed": 0.2},
}
BACKLASH = {
    1: {"gain": {"morale": -0.3}},
    2: {"gain": {"morale": -0.35}, "consume": {"stamina": 0.15}},
    3: {"gain": {"morale": -0.4}, "consume": {"stamina": 0.15}, "moveSpeed": -0.1},
    4: {"gain": {"morale": -0.5}, "consume": {"stamina": 0.2, "satiety": 0.1}, "moveSpeed": -0.1},
    5: {"gain": {"morale": -0.5}, "consume": {"stamina": 0.2, "satiety": 0.15}, "moveSpeed": -0.15},
}
BRAND = {"gain": {"morale": -0.6}, "consume": {"stamina": 0.2, "satiety": 0.2}, "moveSpeed": -0.3}


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def half_up(x):
    return int(x + 0.5) if x >= 0 else -int(-x + 0.5)


def blocks():
    merged = {}
    for path in sorted((MOD / "data").glob("*.json")):
        for name, entries in load(path).items():
            merged[name] = merged.get(name, []) + entries
    return merged


def check_mod(fail):
    mod = load(MOD / "mod.json")
    if (mod.get("format"), mod.get("api")) != (23, 7):
        fail(f"mod.json 的 format/api 是 {mod.get('format')}/{mod.get('api')}")
    if mod.get("id") != "com.local.survivallog.challenge_pact":
        fail(f"mod.json 的 id 是 {mod.get('id')}")
    if mod.get("permissions") not in (None, []):
        fail("mod.json 写了 permissions")
    if not set(mod.get("tags", [])) <= TAGS:
        fail(f"mod.json 的 tags 越界：{mod.get('tags')}")


def check_items(fail, items):
    by_key = {item["key"]: item for item in items}
    want = {f"pact_tonic_t{tier}_d{diff}" for tier in range(1, 6) for diff in range(1, 5)}
    want |= {"pact_ration", "pact_tea", "pact_medal"}
    if set(by_key) != want:
        fail(f"物品的键不对：多了 {sorted(set(by_key) - want)}，少了 {sorted(want - set(by_key))}")
    for tier in range(1, 6):
        for diff in range(1, 5):
            item = by_key.get(f"pact_tonic_t{tier}_d{diff}") or {}
            food = {DIMS[i]: n for i, n in enumerate(half_up(b * DIFFS[diff - 1]) for b in POTION[tier - 1]) if n > 0}
            if item.get("food") != food:
                fail(f"补剂 {tier}/{diff} 的 food 是 {item.get('food')}，应为 {food}")
            for field, value in (("kind", "medicine"), ("appearanceOf", 2413), ("useTimes", 1), ("shelfLifeDays", 5)):
                if item.get(field) != value:
                    fail(f"补剂 {tier}/{diff} 的 {field} 是 {item.get(field)}")
            for lang in ("zh", "en"):
                if not all(str(n) in item.get("desc", {}).get(lang, "") for n in food.values()):
                    fail(f"补剂 {tier}/{diff} 的 {lang} 描述里没写全数字")
    expected = {
        "pact_ration": {"kind": "food", "subCategory": 1, "appearanceOf": 2101, "shelfLifeDays": 60,
                        "food": {"satiety": 30, "morale": 5}},
        "pact_tea": {"kind": "medicine", "appearanceOf": 2003, "useTimes": 1, "addBuffs": ["buff:pact_tea_buff"]},
        "pact_medal": {"kind": "medicine", "appearanceOf": 2411, "useTimes": 1, "addBuffs": ["buff:pact_medal_buff"]},
    }
    for key, fields in expected.items():
        item = by_key.get(key) or {}
        for field, value in fields.items():
            if item.get(field) != value:
                fail(f"{key} 的 {field} 是 {item.get(field)}，应为 {value}")
    for key, item in by_key.items():
        if item.get("tradable") is True:
            fail(f"{key} 不该可交易")
        for field in ("name", "desc"):
            if set(item.get(field, {})) != {"zh", "en"}:
                fail(f"{key} 的 {field} 不是中英各一份")


def check_buffs(fail, buffs):
    by_key = {buff["key"]: buff for buff in buffs}
    want = {f"pact_ward_{n}" for n in range(1, 6)} | {f"pact_backlash_{n}" for n in range(1, 6)}
    want |= {"pact_brand_1", "pact_brand_2", "pact_tea_buff", "pact_medal_buff"}
    want |= {f"pact_cap_up_{i:02d}" for i in range(1, 35)} | {f"pact_cap_down_{i}" for i in range(1, 12)}
    if set(by_key) != want:
        fail(f"Buff 的键不对：多了 {sorted(set(by_key) - want)}，少了 {sorted(want - set(by_key))}")
    for n in range(1, 6):
        ward, backlash = by_key.get(f"pact_ward_{n}", {}), by_key.get(f"pact_backlash_{n}", {})
        if (ward.get("durationSec"), ward.get("rates")) != (259200, WARD[n]):
            fail(f"pact_ward_{n} 不对：{ward.get('durationSec')} {ward.get('rates')}")
        if (backlash.get("durationSec"), backlash.get("rates")) != (86400, BACKLASH[n]):
            fail(f"pact_backlash_{n} 不对：{backlash.get('durationSec')} {backlash.get('rates')}")
    brand1, brand2 = by_key.get("pact_brand_1", {}), by_key.get("pact_brand_2", {})
    if (brand1.get("durationSec"), brand1.get("rates"), brand1.get("endBuffs")) != (259200, BRAND, ["buff:pact_brand_2"]):
        fail("pact_brand_1 不对")
    if (brand2.get("durationSec"), brand2.get("rates"), brand2.get("endBuffs")) != (259200, BRAND, None):
        fail("pact_brand_2 不对")
    tea = by_key.get("pact_tea_buff", {})
    if (tea.get("durationSec"), tea.get("rates")) != (43200, {"consume": {"morale": -0.3}}):
        fail("pact_tea_buff 不对")
    medal = by_key.get("pact_medal_buff", {})
    if (medal.get("durationSec"), medal.get("rates")) != (259200, {"consume": {"morale": -0.2, "stamina": -0.2}}):
        fail("pact_medal_buff 不对")
    four = ("satiety", "morale", "stamina", "vitality")
    for i, value in enumerate(UP, start=1):
        buff = by_key.get(f"pact_cap_up_{i:02d}", {})
        if (buff.get("permanent"), buff.get("maxStats")) != (True, {name: value for name in four}):
            fail(f"pact_cap_up_{i:02d} 不对")
    for i, value in enumerate(DOWN, start=1):
        buff = by_key.get(f"pact_cap_down_{i}", {})
        caps = {name: -value for name in ("satiety", "morale", "stamina")}
        if (buff.get("permanent"), buff.get("maxStats")) != (True, caps):
            fail(f"pact_cap_down_{i} 不对")
    for key, buff in by_key.items():
        for field in ("name", "desc"):
            if set(buff.get(field, {})) != {"zh", "en"}:
                fail(f"{key} 的 {field} 不是中英各一份")


def check_recipes(fail, recipes):
    expected = {
        "pact_ration_recipe": ([2101, 2101, 20001], ["item:pact_ration"]),
        "pact_tea_recipe": ([2169, 2169], ["item:pact_tea"]),
        "pact_medal_recipe": ([20004, 20104, 20001], ["item:pact_medal"]),
    }
    by_key = {recipe["key"]: recipe for recipe in recipes}
    if set(by_key) != set(expected):
        fail(f"配方的键不对：{sorted(by_key)}")
    for key, (materials, products) in expected.items():
        recipe = by_key.get(key, {})
        if (recipe.get("locked"), recipe.get("materials"), recipe.get("products")) != (True, materials, products):
            fail(f"{key} 不对")


def check_texts(fail, texts):
    by_key = {}
    for entry in texts:
        if not re.match(r"^[a-z0-9_]{1,48}$", entry.get("key", "")):
            fail(f"飘字 key 不合法：{entry.get('key')}")
        by_key.setdefault(entry["key"], entry)
        if entry["text"]["zh"].count("{") != entry["text"]["en"].count("{"):
            fail(f"飘字 {entry['key']} 中英填空位数不等")
    used = set()
    for path in sorted((MOD / "scripts").rglob("*.lua")):
        source = path.read_text(encoding="utf-8-sig")
        used |= set(re.findall(r'hint\.(?:show|float)\(\s*"([a-z0-9_]+)"', source))
    missing = used - set(by_key)
    if missing:
        fail(f"脚本里用了 texts 没有的飘字：{sorted(missing)}")


def check_scripts(fail, data):
    for entries in data.get("windows", []) + data.get("items", []):
        module = entries.get("script")
        if module and not (MOD / "scripts" / (module.replace(".", "/") + ".lua")).exists():
            fail(f"数据里的 script 指向不存在的模块：{module}")


def main():
    problems = []
    data = blocks() if (MOD / "data").is_dir() else {}
    if not data:
        print("DATA_FAIL 找不到 mods/challenge_pact/data")
        return 1
    check_mod(problems.append)
    check_items(problems.append, data.get("items", []))
    check_buffs(problems.append, data.get("buffs", []))
    check_recipes(problems.append, data.get("recipes", []))
    check_texts(problems.append, data.get("texts", []))
    check_scripts(problems.append, data)
    if problems:
        print("\n".join(f"DATA_FAIL {problem}" for problem in problems))
        return 1
    print("DATA_OK")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
