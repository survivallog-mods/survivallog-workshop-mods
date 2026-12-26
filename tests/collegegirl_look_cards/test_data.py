import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MOD = ROOT / "mods" / "collegegirl_look_cards"
GUIDE = Path(r"E:\SteamLibrary\steamapps\common\Survival Log\Mods\_Guide")
TAGS = {"Food", "Cooking", "Crafting", "Balance", "Difficulty", "Decoration", "Quality of Life"}
CARD = ["card:evening_dress"]


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def blocks():
    merged = {}
    for path in sorted((MOD / "data").glob("*.json")):
        for name, entries in load(path).items():
            merged[name] = merged.get(name, []) + entries
    return merged


def check_mod(fail):
    mod = load(MOD / "mod.json")
    if (mod.get("format"), mod.get("api")) != (23, 8):
        fail(f"mod.json 的 format/api 是 {mod.get('format')}/{mod.get('api')}")
    if mod.get("id") != "com.local.survivallog.collegegirl_look_cards":
        fail(f"mod.json 的 id 是 {mod.get('id')}")
    if mod.get("workshopItem") != "3858166437":
        fail(f"mod.json 的 workshopItem 是 {mod.get('workshopItem')}")
    if mod.get("permissions") not in (None, []):
        fail("mod.json 写了 permissions")
    if not set(mod.get("tags", [])) <= TAGS:
        fail(f"mod.json 的 tags 越界：{mod.get('tags')}")
    if "含脚本" not in mod.get("description", {}).get("zh", ""):
        fail("简介没写明含脚本")


def check_cards(fail, cards):
    if len(cards) != 1:
        fail(f"选人卡有 {len(cards)} 张，应该是 1 张")
        return
    card = cards[0]
    if (card.get("key"), card.get("storyOf")) != ("evening_dress", "neighborgirl"):
        fail(f"卡的 key / storyOf 变成了 {card.get('key')} / {card.get('storyOf')}")
    if card.get("name", {}).get("zh") != "香槟千金":
        fail(f"卡名是 {card.get('name')}")
    if len(card.get("summary", {}).get("zh", "")) > 64 or len(card.get("description", {}).get("zh", "")) > 1000:
        fail("卡的简介超过 64 字或背景超过 1000 字")
    if "以大学生的经历为底" not in card.get("description", {}).get("zh", ""):
        fail("背景没写「以大学生的经历为底」")
    look = (card.get("portrait"), card.get("model"))
    if look != ("icons/card_evening_dress.jpg", "models/collegegirl_evening_dress.glb"):
        fail(f"卡的立绘或模型路径变了：{look}")


CAP3 = {"satiety": 15, "stamina": 15, "vitality": 15}
BUFFS = {
    "heiress_fine_food": {"permanent": True, "maxStats": CAP3, "gainFromFood": {
        "satiety": {"staple": -0.3}, "morale": {"meat": 0.3, "fish": 0.3, "fruit": 0.3}}},
    "heiress_horsemanship": {"permanent": True, "maxStats": CAP3, "rates": {"consume": {"stamina": -0.5}}},
    "heiress_family_doctor": {"permanent": True, "maxStats": CAP3, "durationMod": {"disease": -0.1}},
    "heiress_glass_heart": {"permanent": True, "maxStats": {"morale": -20}, "rates": {
        "consume": {"morale": 0.2}, "gain": {"morale": -0.6}},
        "when": {"night": True, "rates": {"consume": {"morale": 0.2}}}},
    "heiress_tipsy": {"durationSec": 21600, "rates": {"gain": {"morale": 1.0}, "moveSpeed": -0.1}},
    "heiress_scarred_heart": {"permanent": True, "maxStats": {"morale": -15}, "rates": {
        "consume": {"morale": 0.1}, "gain": {"morale": -0.4}}},
    "heiress_grown_heart": {"permanent": True, "maxStats": {"morale": -10}, "rates": {"gain": {"morale": -0.2}}},
}
BUFF_NAMES = {
    "heiress_fine_food": "锦衣玉食", "heiress_horsemanship": "常年马术", "heiress_family_doctor": "家庭医生",
    "heiress_glass_heart": "玻璃心", "heiress_tipsy": "微醺", "heiress_scarred_heart": "结痂的心",
    "heiress_grown_heart": "长出来的心",
}
PERMANENT_FORBIDDEN = ("perTick", "intervalSec", "onEnd", "endBuffs", "stack", "tickChance", "durationSec")


def check_buffs(fail, buffs):
    by_key = {buff["key"]: buff for buff in buffs}
    if by_key.keys() != BUFFS.keys():
        fail(f"Buff 的键不对：多了 {sorted(set(by_key) - set(BUFFS))}，少了 {sorted(set(BUFFS) - set(by_key))}")
    for key, want in BUFFS.items():
        buff = by_key.get(key) or {}
        for field, value in want.items():
            if buff.get(field) != value:
                fail(f"{key} 的 {field} 是 {buff.get(field)}")
        if buff.get("name", {}).get("zh") != BUFF_NAMES.get(key):
            fail(f"{key} 的名字不对")
        if not buff.get("name", {}).get("en") or not buff.get("desc", {}).get("zh") or not buff.get("desc", {}).get("en"):
            fail(f"{key} 缺英文或描述")
        if want.get("permanent") and any(field in buff for field in PERMANENT_FORBIDDEN):
            fail(f"{key} 是永久特质，不该写 {PERMANENT_FORBIDDEN} 里的字段")


ITEMS = {
    "heiress_champagne": {"kind": "food", "subCategory": 10, "appearanceOf": 2156, "useTimes": 1,
                          "shelfLifeDays": 360, "price": 400, "food": {"morale": 60},
                          "addBuffs": ["buff:heiress_tipsy"]},
    "heiress_pearls": {"kind": "material", "appearanceOf": 20105, "price": 1000, "tradable": True, "shreddable": False},
    "heiress_blackcard": {"kind": "material", "appearanceOf": 20374, "price": 1000, "tradable": False, "shreddable": False},
}
TEXTS = [
    "heiress_hint_bag_sms", "heiress_talk_bag_found", "heiress_hint_bag_claimed",
    "heiress_hint_bag_later", "heiress_hint_bag_blocked", "heiress_hint_memory",
    "heiress_hint_grown", "heiress_hint_scarred", "heiress_hint_scarred_escape",
    "heiress_talk_riot", "heiress_hint_diy_h", "heiress_hint_diy_c",
]


def check_items(fail, items):
    by_key = {item["key"]: item for item in items}
    if by_key.keys() != ITEMS.keys():
        fail(f"物品的键不对：多了 {sorted(set(by_key) - set(ITEMS))}，少了 {sorted(set(ITEMS) - set(by_key))}")
    for key, want in ITEMS.items():
        item = by_key.get(key) or {}
        for field, value in want.items():
            if item.get(field) != value:
                fail(f"{key} 的 {field} 是 {item.get(field)}")
        if not item.get("name", {}).get("en") or not item.get("desc", {}).get("zh") or not item.get("desc", {}).get("en"):
            fail(f"{key} 缺英文或描述")


def check_texts(fail, texts):
    by_key = set()
    for entry in texts:
        if not re.match(r"^[a-z0-9_]{1,48}$", entry.get("key", "")):
            fail(f"飘字 key 不合法：{entry.get('key')}")
        by_key.add(entry.get("key"))
        if not entry.get("text", {}).get("zh") or not entry.get("text", {}).get("en"):
            fail(f"飘字 {entry.get('key')} 缺中文或英文")
    if by_key != set(TEXTS):
        fail(f"飘字的键不对：多了 {sorted(by_key - set(TEXTS))}，少了 {sorted(set(TEXTS) - by_key)}")
    used = set()
    for path in sorted((MOD / "scripts").rglob("*.lua")):
        used |= set(re.findall(r'(?:hint\.(?:show|float)|talk\.say)\(\s*"([a-z0-9_]+)"', path.read_text(encoding="utf-8-sig")))
    if used - by_key:
        fail(f"脚本里用了 texts 没有的文本：{sorted(used - by_key)}")


CONTACTS = {"heiress_mom": "妈妈", "heiress_steward": "陈伯"}
MOM, UNCLE = "contact:heiress_mom", "contact:heiress_steward"
SMS_FROM = {
    "heiress_sms_steward_intro": UNCLE, "heiress_sms_mom_intro": MOM, "heiress_sms_mom_worried": MOM,
    "heiress_sms_steward_pack1": UNCLE, "heiress_sms_steward_pack2": UNCLE,
    "heiress_sms_steward_pack3": UNCLE, "heiress_sms_steward_pack4": UNCLE,
    "heiress_sms_mom_reply": MOM, "heiress_sms_steward_route": UNCLE,
    "heiress_sms_mom_letter": MOM, "heiress_sms_steward_sorry": UNCLE,
}
SMS_REPLIES = {"heiress_sms_steward_pack3", "heiress_sms_steward_pack4"}


def check_contacts(fail, contacts, messages):
    got = {contact["key"]: contact for contact in contacts}
    if got.keys() != CONTACTS.keys():
        fail(f"联系人的键不对：{sorted(got)}")
    for key, contact in got.items():
        if contact.get("name", {}).get("zh") != CONTACTS.get(key) or not contact.get("name", {}).get("en"):
            fail(f"{key} 的名字不对")
        history = contact.get("history", [])
        if not 1 <= len(history) <= 20:
            fail(f"{key} 的灾前记录有 {len(history)} 条")
        for line in history:
            text = line.get("text", {}).get("zh", "")
            if line.get("from") not in ("them", "me") or not 0 < len(text) <= 300:
                fail(f"{key} 有一条灾前记录不合法：{text[:20]}")
    by_key = {message["key"]: message for message in messages}
    if by_key.keys() != SMS_FROM.keys():
        fail(f"短信的键不对：多了 {sorted(set(by_key) - set(SMS_FROM))}，少了 {sorted(set(SMS_FROM) - set(by_key))}")
    for key, message in by_key.items():
        text = message.get("text", {}).get("zh", "")
        if message.get("from") != SMS_FROM.get(key) or not 0 < len(text) <= 300:
            fail(f"{key} 的发信人或正文长度不对")
        if not message.get("text", {}).get("en"):
            fail(f"{key} 缺英文")
        if "order" in message:
            fail(f"{key} 写了日常短信，应该全部定点发送")
        if len(set(message) & {"replies", "event", "order"}) > 1:
            fail(f"{key} 同时写了 replies、event、order 里的几个")
        if key in SMS_REPLIES:
            replies = message.get("replies", [])
            if len(replies) != 2:
                fail(f"{key} 应该有 2 条 replies")
            for rep in replies:
                zh, en = rep.get("text", {}).get("zh", ""), rep.get("text", {}).get("en", "")
                if not 0 < len(zh) <= 24 or not 0 < len(en) <= 24:
                    fail(f"{key} 的回复超长或缺语言：{rep}")
    if by_key.get("heiress_sms_mom_letter", {}).get("event") != "heiress_mom_letter":
        fail("妈妈的信没有挂在事件 heiress_mom_letter 上")


def has_component_type(node, kind):
    if isinstance(node, dict):
        if node.get("type") == kind:
            return True
        return any(has_component_type(v, kind) for v in node.values())
    if isinstance(node, list):
        return any(has_component_type(v, kind) for v in node)
    return False


def check_window_and_settings(fail, settings, windows):
    by_set = {s["key"]: s for s in settings}
    if by_set.keys() != {"opening_cash"}:
        fail(f"设置项的键不对：{sorted(by_set)}")
    else:
        cash = by_set["opening_cash"]
        if cash.get("type") != "select" or cash.get("default") != 4 or len(cash.get("options", [])) != 10:
            fail(f"opening_cash 配置不对：{cash}")
    by_win = {w["key"]: w for w in windows}
    if by_win.keys() != {"heiress_bag"}:
        fail(f"窗口的键不对：{sorted(by_win)}")
    else:
        bag = by_win["heiress_bag"]
        if bag.get("script") != "heiress.bag" or bag.get("gameEntry") is not True or bag.get("mode") == "widget":
            fail(f"heiress_bag 窗口配置不对：{bag.get('script')}/{bag.get('gameEntry')}/{bag.get('mode')}")
        if bag.get("size") != "l" or not bag.get("ambience"):
            fail(f"heiress_bag 窗口尺寸或动效不对：{bag.get('size')}/{bag.get('ambience')}")
        if has_component_type(bag.get("root"), "select"):
            fail("heiress_bag 窗口内不应出现 select 下拉选择组件（只能在 Mod 设置页配置）")


def check_script_refs(fail, data):
    keys = {"buff": {buff["key"] for buff in data.get("buffs", [])},
            "item": {item["key"] for item in data.get("items", [])}}
    for path in sorted((MOD / "scripts").rglob("*.lua")):
        for ref in sorted(set(re.findall(r'"((?:buff|item):[a-z0-9_]+)"', path.read_text(encoding="utf-8-sig")))):
            kind, key = ref.split(":", 1)
            if key not in keys[kind]:
                fail(f"{path.relative_to(MOD).as_posix()} 引用了不存在的 {ref}")


ICONS = {"heiress_champagne": "icons/champagne.png", "heiress_pearls": "icons/pearls.png",
         "heiress_blackcard": "icons/black_card.png"}


def check_icons(fail, items):
    for item in items:
        want = ICONS.get(item["key"])
        if want is None:
            continue
        if item.get("icon") != want:
            fail(f"{item['key']} 的 icon 是 {item.get('icon')}，应该是 {want}")
        path = MOD / want
        if not path.is_file():
            fail(f"图标文件不存在：{want}")
        elif path.stat().st_size > 512 * 1024:
            fail(f"图标超过 512 KB：{want}")


def main():
    problems = []
    data = blocks()
    check_mod(problems.append)
    check_cards(problems.append, data.get("characterCards", []))
    check_buffs(problems.append, data.get("buffs", []))
    check_items(problems.append, data.get("items", []))
    check_icons(problems.append, data.get("items", []))
    check_texts(problems.append, data.get("texts", []))
    check_contacts(problems.append, data.get("contacts", []), data.get("messages", []))
    check_window_and_settings(problems.append, data.get("settings", []), data.get("windows", []))
    check_script_refs(problems.append, data)
    if problems:
        print("\n".join(f"DATA_FAIL {problem}" for problem in problems))
        return 1
    print("DATA_OK")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
