import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "mods" / "challenge_pact" / "data"
UP = [1, 2, 4, 8] + [15] * 30
DOWN = [1, 2, 4, 8, 16] + [20] * 6
TIERS = ("一档", "二档", "三档", "四档", "五档")
DIFFS = (("轻度", "Light", 0.5), ("中度", "Moderate", 1), ("重度", "Severe", 1.5), ("极重", "Extreme", 2))
DIMS = (("morale", "心态", "morale"), ("stamina", "精力", "stamina"), ("satiety", "饱腹", "satiety"), ("vitality", "生命", "life"))
POTION = ((5, 5), (10, 10), (10, 10, 10), (15, 15, 15, 5), (15, 15, 15, 10))
FOUR = ("satiety", "morale", "stamina", "vitality")
THREE = ("satiety", "morale", "stamina")


def half_up(x):
    return int(math.floor(x + 0.5))


def tonic(tier, diff):
    zh_diff, en_diff, mult = DIFFS[diff - 1]
    parts = [half_up(base * mult) for base in POTION[tier - 1]]
    kept = [(i, n) for i, n in enumerate(parts) if n > 0]
    return {
        "key": f"pact_tonic_t{tier}_d{diff}",
        "kind": "medicine",
        "name": {"zh": f"契约补剂（{TIERS[tier - 1]}·{zh_diff}）", "en": f"Pact Tonic (Tier {tier} · {en_diff})"},
        "desc": {
            "zh": "守约的馈赠。使用后：" + "、".join(f"{DIMS[i][1]} +{n}" for i, n in kept) + "。",
            "en": "The pact's reward. On use: " + ", ".join(f"{DIMS[i][2]} +{n}" for i, n in kept) + ".",
        },
        "appearanceOf": 2413,
        "useTimes": 1,
        "shelfLifeDays": 5,
        "food": {DIMS[i][0]: n for i, n in kept},
    }


def cap_buffs():
    buffs = []
    for i, value in enumerate(UP, start=1):
        buffs.append({
            "key": f"pact_cap_up_{i:02d}",
            "name": {"zh": f"契约上限 +{value}", "en": f"Pact Cap +{value}"},
            "desc": {"zh": f"守约的馈赠：四项属性上限各 +{value}。", "en": f"The pact's reward: all four stat caps +{value}."},
            "permanent": True,
            "maxStats": {name: value for name in FOUR},
        })
    for i, value in enumerate(DOWN, start=1):
        buffs.append({
            "key": f"pact_cap_down_{i}",
            "name": {"zh": f"契约上限 -{value}", "en": f"Pact Cap -{value}"},
            "desc": {"zh": f"破戒的代价：饱腹、心态、精力上限各 -{value}。",
                     "en": f"The price of a breach: satiety, morale and stamina caps -{value}."},
            "permanent": True,
            "maxStats": {name: -value for name in THREE},
        })
    return buffs


def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def main():
    tonics = [tonic(tier, diff) for tier in range(1, 6) for diff in range(1, 5)]
    buffs = cap_buffs()
    dump(DATA / "pact_tonics.json", {"items": tonics})
    dump(DATA / "pact_caps.json", {"buffs": buffs})
    print(f"GEN_OK {len(buffs)} buffs, {len(tonics)} items")


if __name__ == "__main__":
    main()
