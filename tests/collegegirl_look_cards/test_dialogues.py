import sys
from test_data import MOD, load, blocks

DIALOGUES = {
    "heiress_hardware": (32, "heiress_hw_done", "收下赠品", [20310] * 2 + [20300] * 2 + [20301] * 2),
    "heiress_market": (25, "heiress_mk_done", "收下心意", [2539, 2118, 2118]),
    "heiress_supermarket": (14, "heiress_sm_done", "收下赠品", [2132, 2132, 2120, 2120]),
    "heiress_renovation": (16, "heiress_rn_done", "收下备件", [20210, 20210, 20312, 20312]),
    "heiress_convenience": (31, "heiress_cv_done", "谢谢，收下了", [2136, 2136, 2132]),
    "heiress_carlot": (41, "heiress_cl_done", "收下应急件", [2400, 2400, 20362]),
}


def check_dialogues(fail, dialogues):
    by_key = {dialogue["key"]: dialogue for dialogue in dialogues}
    if by_key.keys() != DIALOGUES.keys():
        fail(f"对话的键不对：{sorted(by_key)}")
        return
    for key, (npc, done, take, items) in DIALOGUES.items():
        start = by_key[key].get("start", {})
        if by_key[key].get("npc") != npc:
            fail(f"{key} 的 NPC 不对")
        if by_key[key].get("conditions") != {"tagsAll": ["heiress"], "tagsNone": [done]}:
            fail(f"{key} 的条件不对")
        lines = start.get("lines", [])
        if not 1 <= len(lines) <= 20:
            fail(f"{key} 的台词数不对")
        for line in lines:
            zh = line.get("text", {}).get("zh", "")
            en = line.get("text", {}).get("en", "")
            if line.get("who") not in ("npc", "me") or not 0 < len(zh) <= 120 or not 0 < len(en) <= 120:
                fail(f"{key} 有一句台词不合法：{zh[:20]} / {en[:20]}")
        options = {option["text"]["zh"]: option for option in start.get("options", [])}
        if options.keys() != {take, "再看看"}:
            fail(f"{key} 的选项不对：{sorted(options)}")
            continue
        reward = options[take].get("rewards", {})
        if reward.get("giveItems") != items or reward.get("addTags") != [done] or options[take].get("end") is not True:
            fail(f"{key} 的奖励或结束方式不对")
        if "rewards" in options["再看看"] or options["再看看"].get("end") is not True:
            fail(f"{key} 的「再看看」不对")
        for option in options.values():
            zh, en = option["text"].get("zh", ""), option["text"].get("en", "")
            if not 0 < len(zh) <= 24 or not 0 < len(en) <= 24:
                fail(f"{key} 的选项长度不合法：{option['text']}")


def main():
    problems = []
    check_dialogues(problems.append, blocks().get("dialogues", []))
    if problems:
        print("\n".join(f"DIALOGUES_FAIL {problem}" for problem in problems))
        return 1
    print("DIALOGUES_OK")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
