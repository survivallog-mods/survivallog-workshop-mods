import re
import sys
from test_data import CARD, MOD, GUIDE, load, blocks

CH = "item:heiress_champagne"
BC = "item:heiress_blackcard"
OFFICIAL = {item["id"] for item in load(GUIDE / "data" / "OfficialItems.json")["items"]}
DIMS = ("satiety", "morale", "stamina", "vitality")
OFFICIAL_TAGS = {"official:TAG_COMPANION_ACTIVATE", "official:TAG_COMPANION_MAN_DEAD", "official:RAIN_ACTIVE"}
OPTION_TEXTS = {
    "heiress_gown_case": ["剪两条做绷带", "一条都不剪"],
    "heiress_blackcard_dead": ["折断扔掉", "收进抽屉"],
    "heiress_neighbor_sandbags": ["让陈伯多送一份", "我自己都顾不上"],
    "heiress_rainy_night": ["开一瓶香槟", "忍着", "给妈妈发消息"],
    "heiress_mirror": ["这才是我", "我不认识她"],
    "heiress_dark_door": ["替他把门关好", "装作不知道"],
    "heiress_mom_letter": ["回一句：我很好", "写一封长信"],
    "heiress_pearls": ["换物资", "留着"],
    "heiress_quiet_evening": ["叠好压进箱底", "披着坐一会儿"],
    "heiress_last_bottle": ["一个人喝", "和对门的人喝", "不开了"],
}
PEARLS = {"items": [{"item": "item:heiress_pearls", "count": 1}]}
NEED_CHAMPAGNE = {"items": [{"item": CH, "count": 1}]}
NEED_BLACKCARD = {"items": [{"item": BC, "count": 1}]}
EXPECT1 = {
    "heiress_afterparty": ((1, 1, 8, 12), {"giveItems": [2409] * 3 + [2402] * 2 + [2115] * 2,
                                           "sms": ["heiress_sms_mom_worried"]}),
    "heiress_gown_cut": (None, {"giveItems": [2400, 2400], "counter": {"key": "tough", "add": 1}}),
    "heiress_gown_kept": (None, {"attributes": {"morale": 5}, "counter": {"key": "escape", "add": 1}}),
    "heiress_card_snap": (None, {"takeItems": [BC], "attributes": {"morale": -5}, "counter": {"key": "tough", "add": 1}}),
    "heiress_card_keep": (None, {"attributes": {"morale": 3}, "counter": {"key": "escape", "add": 1}}),
    "heiress_share_on": (None, {"addTags": ["heiress_share_on"]}),
    "heiress_share_off": (None, {"attributes": {"morale": 5}}),
    "heiress_rain_drink": (None, {"takeItems": [CH], "addBuffs": ["buff:heiress_tipsy"], "attributes": {"morale": 50}}),
    "heiress_rain_endure": (None, {"attributes": {"morale": -8}, "script": "heiress.actions"}),
    "heiress_rain_mom": (None, {"sms": ["heiress_sms_mom_reply"], "attributes": {"morale": 3}}),
    "heiress_mirror_accept": (None, {"counter": {"key": "tough", "add": 1}}),
    "heiress_mirror_deny": (None, {"attributes": {"morale": -5}, "counter": {"key": "escape", "add": 1}}),
    "heiress_first_bloom": (None, {"attributes": {"morale": 10}, "counter": {"key": "tough", "add": 1}}),
    "heiress_dark_close": (None, {"attributes": {"morale": -10}}),
    "heiress_dark_ignore": (None, {"attributes": {"morale": -5}, "counter": {"key": "escape", "add": 1}}),
    "heiress_last_route": ((21, 22, None, None), {"attributes": {"morale": -10},
                                                  "sms": ["heiress_sms_steward_route"], "addTags": ["heiress_route_cut"]}),
    "heiress_mom_short": (None, {"attributes": {"morale": 5}, "addTags": ["heiress_mom_gone"]}),
    "heiress_mom_long": (None, {"attributes": {"morale": -5}, "addTags": ["heiress_mom_gone"]}),
    "heiress_pearls_sold": (None, {"takeItems": ["item:heiress_pearls"],
                                   "giveItems": [2401] * 2 + [2405] * 3 + [2115] * 8 + [2123] * 3 + [2101] * 4,
                                   "addTags": ["heiress_pearls_sold"]}),
    "heiress_pearls_kept": (None, {"attributes": {"morale": -5}, "addTags": ["heiress_pearls_kept"]}),
    "heiress_empty_parcel": ((27, 28, None, None), {"attributes": {"morale": -10},
                                                    "sms": ["heiress_sms_steward_sorry"], "addTags": ["heiress_steward_gone"]}),
}
PACKS = {
    4: ([2915, 2401] + [2115] * 6 + [2123] * 4 + [2111] * 2 + [2539] + [2409] * 3, "heiress_sms_steward_pack1"),
    9: ([2401] + [2402] * 2 + [2115] * 5 + [2123] * 3 + [2146] * 2 + [2101] * 2, "heiress_sms_steward_pack2"),
    14: ([2401] + [2405] * 2 + [2169] * 2 + [2115] * 4 + [2101] * 3, "heiress_sms_steward_pack3"),
    18: ([2115] * 3 + [2409] * 2 + [2402], "heiress_sms_steward_pack4"),
}
PART1 = set(EXPECT1) | set(OPTION_TEXTS) | {f"heiress_pack{num}{suffix}" for num in range(1, len(PACKS) + 1) for suffix in ("", "_shared", "_lost")}
NEIGHBOR = {"items": [{"item": CH, "count": 1}], "tagsAll": ["heiress_neighbor_close"], "tagsNone": ["heiress_neighbor_gone"]}
EXPECT2 = {
    "heiress_diy": ((29, 30, None, None), {"attributes": {"morale": 10}, "counter": {"key": "tough", "add": 2},
                                          "addTags": ["heiress_diy_done"], "removeTags": ["heiress_diy_open"]}),
    "heiress_neighbor_gift": (None, {"giveItems": [2115] * 2 + [2123] * 3, "attributes": {"morale": 10}}),
    "heiress_quiet_fold": (None, {"counter": {"key": "tough", "add": 1}}),
    "heiress_quiet_wear": (None, {"attributes": {"morale": 5}, "counter": {"key": "escape", "add": 1}}),
    "heiress_windowsill_kept": ((41, None, None, None), {"attributes": {"morale": 10}, "addTags": ["heiress_story_done"]}),
    "heiress_windowsill_sold": ((41, None, None, None), {"attributes": {"morale": 10}, "addTags": ["heiress_story_done"]}),
}
PART2 = set(EXPECT2) | {"heiress_last_bottle", "heiress_finale_alone", "heiress_finale_shared", "heiress_finale_keep"}


def item_ok(ref, item_keys):
    return ref in OFFICIAL if type(ref) is int else ref.startswith("item:") and ref[5:] in item_keys


def rewards_of(event):
    return [event.get("rewards", {}), event.get("task", {}).get("failRewards", {})]


def check_reward(fail, where, reward, sms, item_keys, buff_keys):
    if len(reward.get("giveItems", [])) > 20:
        fail(f"{where} 的 giveItems 超过 20 项")
    for ref in reward.get("giveItems", []) + reward.get("takeItems", []):
        if not item_ok(ref, item_keys):
            fail(f"{where} 引用了不存在的物品 {ref}")
    for ref in reward.get("addBuffs", []):
        if not ref.startswith("buff:") or ref[5:] not in buff_keys:
            fail(f"{where} 引用了不存在的 Buff {ref}")
    for dim, value in reward.get("attributes", {}).items():
        if dim not in DIMS or not -50 <= value <= 50 or value == 0:
            fail(f"{where} 的属性 {dim} {value} 越界")
    for key in reward.get("sms", []):
        if key not in sms:
            fail(f"{where} 发了不存在的短信 {key}")
    if "counter" in reward and not 1 <= reward["counter"].get("add", 0) <= 100:
        fail(f"{where} 的 counter.add 越界")


def check_cond(fail, where, cond, written, item_keys):
    for field in ("tagsAll", "tagsNone", "tagsAny"):
        for name in cond.get(field, []):
            if name not in written and name not in OFFICIAL_TAGS:
                fail(f"{where} 读了没人写的标签 {name}")
    for need in cond.get("items", []):
        if not item_ok(need.get("item"), item_keys) or not 1 <= need.get("count", 0) <= 20:
            fail(f"{where} 的物品条件不对：{need}")


def check_events(fail, data):
    events = data.get("events", [])
    by_key = {event["key"]: event for event in events}
    if len(by_key) != len(events):
        fail("事件 key 有重复")
    item_keys = {item["key"] for item in data.get("items", [])}
    buff_keys = {buff["key"] for buff in data.get("buffs", [])}
    sms = {message["key"] for message in data.get("messages", [])}
    written = {"heiress"}
    for path in sorted((MOD / "scripts").rglob("*.lua")):
        written |= set(re.findall(r'tag\.add\(\s*"([a-z0-9_:]+)"', path.read_text(encoding="utf-8-sig")))
    written |= {name for event in events for reward in rewards_of(event) for name in reward.get("addTags", [])}
    option_targets = {option["event"] for event in events for option in event.get("options", [])}
    sent = set()
    for event in events:
        key, trig = event["key"], event.get("trigger")
        for field, what in (("name", "名字"), ("desc", "正文")):
            if not event.get(field, {}).get("zh") or not event.get(field, {}).get("en"):
                fail(f"{key} 的{what}缺中文或英文")
        if not 20 <= len(event.get("desc", {}).get("zh", "")) <= 400:
            fail(f"{key} 的正文长度不对")
        if "ok" in event:
            oz, oe = event["ok"].get("zh", ""), event["ok"].get("en", "")
            if not 0 < len(oz) <= 16 or not 0 < len(oe) <= 16:
                fail(f"{key} 的 ok 按钮文案不合法：{event['ok']}")
        if trig:
            if trig.get("protagonists") != CARD:
                fail(f"{key} 没有只给这张卡")
            if "heiress" not in trig.get("conditions", {}).get("tagsAll", []):
                fail(f"{key} 的条件没带 heiress 标签")
            if trig.get("chance") != 1:
                fail(f"{key} 的 chance 不是 1")
            if trig["dayMin"] > trig.get("dayMax", 999):
                fail(f"{key} 的 dayMin 大于 dayMax")
            check_cond(fail, key, trig.get("conditions", {}), written, item_keys)
        if "options" in event and "task" in event:
            fail(f"{key} 同时写了 options 和 task")
        if "options" in event:
            if "rewards" in event:
                fail(f"{key} 是选择型，不该写 rewards")
            if all("requires" in option for option in event["options"]):
                fail(f"{key} 的每个选项都有 requires")
            for option in event["options"]:
                target = by_key.get(option["event"])
                if target is None:
                    fail(f"{key} 的选项指向不存在的 {option['event']}")
                elif "trigger" in target:
                    fail(f"{key} 的选项指向了带 trigger 的 {option['event']}")
                if len(option.get("text", {}).get("zh", "")) > 12 or not option.get("text", {}).get("en"):
                    fail(f"{key} 的选项文字太长或缺英文")
                check_cond(fail, key, option.get("requires", {}), written, item_keys)
        if "task" in event:
            check_cond(fail, key, event["task"].get("conditions", {}), written, item_keys)
        for reward in rewards_of(event):
            check_reward(fail, key, reward, sms, item_keys, buff_keys)
            sent |= set(reward.get("sms", []))
    for key, want in OPTION_TEXTS.items():
        got = [option["text"]["zh"] for option in by_key.get(key, {}).get("options", [])]
        if got != want:
            fail(f"{key} 的选项是 {got}")
    for key, (days, want) in EXPECT1.items():
        event, reward = by_key.get(key, {}), by_key.get(key, {}).get("rewards", {})
        for field, value in want.items():
            if reward.get(field) != value:
                fail(f"{key} 的 {field} 是 {reward.get(field)}")
        if days:
            trig = event.get("trigger", {})
            got = (trig.get("dayMin"), trig.get("dayMax"), trig.get("hourMin"), trig.get("hourMax"))
            if got != days:
                fail(f"{key} 的天数时段是 {got}")
    for key, (days, want) in EXPECT2.items():
        event, reward = by_key.get(key, {}), by_key.get(key, {}).get("rewards", {})
        for field, value in want.items():
            if reward.get(field) != value:
                fail(f"{key} 的 {field} 是 {reward.get(field)}")
        if days:
            trig = event.get("trigger", {})
            got = (trig.get("dayMin"), trig.get("dayMax"), trig.get("hourMin"), trig.get("hourMax"))
            if got != days:
                fail(f"{key} 的天数时段是 {got}")
    for num, (n, (plain, sms_key)) in enumerate(PACKS.items(), 1):
        shared = plain.copy()
        shared.remove(2115)
        got_tag = f"heiress_pack{num}_got"
        for suffix, items, field in (("", plain, "tagsNone"), ("_shared", shared, "tagsAll"), ("_lost", plain, "tagsAll")):
            key = f"heiress_pack{num}{suffix}"
            event = by_key.get(key, {})
            trig, reward = event.get("trigger", {}), event.get("rewards", {})
            cond = trig.get("conditions", {})
            if (trig.get("dayMin"), trig.get("dayMax"), trig.get("recheck")) != (n, n + 1, True):
                fail(f"{key} 的天数或 recheck 不对：{trig}")
            if "heiress_share_on" not in cond.get(field, []):
                fail(f"{key} 没有按分享与否互斥")
            if got_tag not in cond.get("tagsNone", []) or got_tag not in reward.get("addTags", []):
                fail(f"{key} 没有防双发互斥标签 {got_tag}")
            if suffix and "heiress_neighbor_gone" not in cond.get("tagsNone" if suffix == "_shared" else "tagsAll", []):
                fail(f"{key} 没有按对门的人是否还在分流")
            if reward.get("giveItems") != items or reward.get("sms") != [sms_key]:
                fail(f"{key} 的物资或短信不对")
            if "ok" not in event:
                fail(f"{key} 缺少自定义 ok 按钮")
    rain = by_key.get("heiress_rainy_night", {})
    trig = rain.get("trigger", {})
    got = (trig.get("dayMin"), trig.get("hourMin"), trig.get("hourMax"), trig.get("repeat"), trig.get("recheck"), trig.get("conditions", {}).get("tagsAll"))
    if got != (6, 19, 23, {"cooldownDays": 3}, True, ["heiress", "official:RAIN_ACTIVE"]):
        fail(f"雨夜的触发条件是 {got}")
    requires = [option.get("requires") for option in rain.get("options", [])]
    if requires != [NEED_CHAMPAGNE, None, {"tagsNone": ["heiress_mom_gone", "heiress_steward_gone"]}]:
        fail(f"雨夜的选项条件是 {requires}")
    for key, tags, day_min, day_max in (
        ("heiress_neighbor_sandbags", "official:TAG_COMPANION_ACTIVATE", 1, None),
        ("heiress_dark_door", "official:TAG_COMPANION_MAN_DEAD", 1, None),
        ("heiress_first_bloom", "heiress_first_harvest", 1, None),
        ("heiress_blackcard_dead", None, 3, 4),
        ("heiress_mirror", None, 12, 12), ("heiress_gown_case", None, 2, 2),
        ("heiress_mom_letter", None, 23, 24), ("heiress_pearls", None, 25, 26),
        ("heiress_quiet_evening", None, 34, 35),
    ):
        trig = by_key.get(key, {}).get("trigger", {})
        want = ["heiress", tags] if tags else ["heiress"]
        if (trig.get("dayMin"), trig.get("dayMax"), trig.get("conditions", {}).get("tagsAll")) != (day_min, day_max, want):
            fail(f"{key} 的触发条件不对：{trig}")
    for key, art in (("heiress_mirror", 51725), ("heiress_first_bloom", 51707), ("heiress_rainy_night", 52725)):
        if by_key.get(key, {}).get("illustrationOf") != art:
            fail(f"{key} 借的插图不对")
    pearls = [option.get("requires") for option in by_key.get("heiress_pearls", {}).get("options", [])]
    if pearls != [PEARLS, None]:
        fail(f"珍珠项链的选项条件是 {pearls}")
    bc_req = [option.get("requires") for option in by_key.get("heiress_blackcard_dead", {}).get("options", [])]
    if bc_req != [NEED_BLACKCARD, None]:
        fail(f"黑卡事件的选项条件是 {bc_req}")
    tough = {event["key"]: reward["counter"]["add"] for event in events for reward in rewards_of(event)
             if reward.get("counter", {}).get("key") == "tough"}
    want_tough = {"heiress_gown_cut": 1, "heiress_card_snap": 1, "heiress_mirror_accept": 1,
                  "heiress_first_bloom": 1, "heiress_diy": 2, "heiress_quiet_fold": 1}
    if tough != want_tough:
        fail(f"写坚韧的奖励是 {tough}")
    for message in data.get("messages", []):
        target = by_key.get(message.get("event"), {})
        if "event" in message and ("trigger" not in target or message["event"] in option_targets):
            fail(f"{message['key']} 挂的事件要带 trigger，且不能是选项指向的事件")
    for path in sorted((MOD / "scripts").rglob("*.lua")):
        sent |= {ref[4:] for ref in re.findall(r'sms\.send\(\s*"(sms:[a-z0-9_]+)"', path.read_text(encoding="utf-8-sig"))}
    sent |= {message["key"] for message in data.get("messages", []) if "event" in message}
    if sent != sms:
        fail(f"短信的收发对不上：没人发 {sorted(sms - sent)}，发了没声明 {sorted(sent - sms)}")
    if set(by_key) != PART1 | PART2:
        fail(f"事件的键不对：多了 {sorted(set(by_key) - (PART1 | PART2))}，少了 {sorted((PART1 | PART2) - set(by_key))}")
    sandbags = by_key.get("heiress_neighbor_sandbags", {}).get("trigger", {}).get("conditions", {})
    if "heiress_neighbor_gone" not in sandbags.get("tagsNone", []):
        fail("对门的人 没有按对门的人是否还在分流")
    diy = by_key.get("heiress_diy", {})
    task = diy.get("task", {})
    if task.get("hours") != 168 or task.get("conditions") != {"tagsAll": ["heiress_diy_h1", "heiress_diy_c2"]}:
        fail(f"靠自己 的任务不对：{task}")
    if task.get("failRewards") != {"attributes": {"morale": -5}, "counter": {"key": "escape", "add": 1},
                                   "addTags": ["heiress_diy_failed"], "removeTags": ["heiress_diy_open", "heiress_diy_h1"]}:
        fail("靠自己 超时的奖励不对")
    for key, day, cond in (
        ("heiress_neighbor_gift", 30, {"tagsAll": ["heiress", "heiress_diy_done", "heiress_share_on"],
                                      "tagsNone": ["heiress_neighbor_gone"]}),
        ("heiress_windowsill_kept", 41, {"tagsAll": ["heiress", "heiress_finale_done"],
                                        "tagsNone": ["heiress_pearls_sold", "heiress_pearls_traded"]}),
        ("heiress_windowsill_sold", 41, {"tagsAll": ["heiress", "heiress_finale_done"],
                                        "tagsAny": ["heiress_pearls_sold", "heiress_pearls_traded"]}),
    ):
        trig = by_key.get(key, {}).get("trigger", {})
        if (trig.get("dayMin"), trig.get("dayMax"), trig.get("conditions"), trig.get("recheck")) != (day, None, cond, True):
            fail(f"{key} 的触发条件不对：{trig}")
    for key, art in (("heiress_diy", 10206), ("heiress_neighbor_gift", 40531)):
        if by_key.get(key, {}).get("illustrationOf") != art:
            fail(f"{key} 借的插图不对")
    bottle = by_key.get("heiress_last_bottle", {})
    btrig = bottle.get("trigger", {})
    if (btrig.get("dayMin"), btrig.get("dayMax"), btrig.get("recheck"), btrig.get("conditions")) != (
        38, None, True, {"tagsAll": ["heiress"], "tagsNone": ["heiress_diy_open"]}
    ):
        fail(f"留到最后的那瓶的触发条件不对：{btrig}")
    bottle_requires = [option.get("requires") for option in bottle.get("options", [])]
    if bottle_requires != [NEED_CHAMPAGNE, NEIGHBOR, None]:
        fail(f"终章的选项条件是 {bottle_requires}")
    for key, morale, buffs in (
        ("heiress_finale_alone", 30, ["buff:heiress_tipsy"]),
        ("heiress_finale_shared", 50, ["buff:heiress_tipsy"]),
        ("heiress_finale_keep", 15, None),
    ):
        rew = by_key.get(key, {}).get("rewards", {})
        if rew.get("script") != "heiress.finale":
            fail(f"{key} 没有指向 heiress.finale")
        if rew.get("attributes") != {"morale": morale} or rew.get("addBuffs") != buffs:
            fail(f"{key} 的终章奖励不对：{rew}")
    for key in ("heiress_finale_alone", "heiress_finale_shared"):
        if by_key.get(key, {}).get("rewards", {}).get("takeItems") != [CH]:
            fail(f"{key} 没有扣香槟")
    if "takeItems" in by_key.get("heiress_finale_keep", {}).get("rewards", {}):
        fail("不开了 不该扣香槟")


def main():
    problems = []
    check_events(problems.append, blocks())
    if problems:
        print("\n".join(f"EVENTS_FAIL {problem}" for problem in problems))
        return 1
    print("EVENTS_OK")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
