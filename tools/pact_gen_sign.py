import json
import re
from pathlib import Path

from pact_sign_texts import RULES, TEXTS

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "mods" / "challenge_pact" / "data"
CONTRACTS = ROOT / "mods" / "challenge_pact" / "scripts" / "pact" / "contracts.lua"

THEME = {
    "accent": "#e5a428",
    "bg": "#151412",
    "card": "#201e1b",
    "text": "#efeae0",
    "textSub": "#a69e91",
}
PALETTE = {
    "seal": "#2b2419",
    "gold": "#f0bd4f",
    "rim": "#52442c",
    "danger": "#2b1918",
    "danger_rim": "#7a3330",
}
DIFFS = (
    ("轻度", "Light", "good", "×0.5"),
    ("中度", "Moderate", "muted", "×1"),
    ("重度", "Severe", "warn", "×1.5"),
    ("极重", "Extreme", "bad", "×2"),
)
LABELS = {
    "breach": ("算破戒", "Breach", "bad"),
    "exempt": ("不算数", "Exempt", "good"),
    "defer": ("可顺延", "Deferred", "accent"),
    "tip": ("小提示", "Tip", "muted"),
}
RULE_META = (
    ("accent", "1–5 档", "Tiers 1–5"),
    ("good", "每日增益", "Daily Buff"),
    ("bad", "连犯加重", "Escalating"),
    ("accent", "×0.5 – ×2", "×0.5 – ×2"),
    ("bad", "不可逆 · 灾变前免费", "Irreversible · Free Pre-Disaster"),
)
ICONS = {
    "vegetarian": 2522, "boozer": 2158, "teetotal": 2156, "nosnack": 2130, "carnivore": 2305,
    "nocraft": 20362, "nocook": 2128, "nogarden": 2536, "nodefense": 20387,
    "goout": 2401, "stayhome": 26141, "earlybird": 20384,
    "nomed": 2406, "nomidnight": 2118, "selfsufficient": 2167,
}


def t(zh, en):
    return {"zh": zh, "en": en}


def say(zh, en, **style):
    return {"type": "text", "text": t(zh, en), **style}


def vis(name, value, op="eq"):
    return {"bind": "win", "name": name, "op": op, "value": value}


def counted(node):
    if isinstance(node, list):
        return sum(counted(item) for item in node)
    if not isinstance(node, dict):
        return 0
    total = 1
    for tab in node.get("tabs", []):
        total += counted(tab.get("children", []))
    return total + counted(node.get("children", []))


def tile(idx, key, diff):
    rec = TEXTS[key]
    zh, en, tone, _ = DIFFS[diff - 1]
    return {
        "type": "row", "gap": "s", "align": "center", "pad": "s",
        "bg": "card", "border": "line", "radius": "m",
        "children": [
            {"type": "icon", "item": ICONS[key], "size": "s"},
            {"type": "button", "id": "pick_" + key, "text": rec["name"], "action": {"do": "script"},
             "basis": "grow", "tip": rec["rule"], "visibleIf": vis("pick", idx, "ne")},
            {"type": "button", "id": "sel_" + key, "tone": "accent", "text": rec["name"],
             "action": {"do": "script"}, "basis": "grow", "tip": rec["rule"], "visibleIf": vis("pick", idx)},
            {"type": "badge", "tone": tone, "text": t(zh, en)},
        ],
    }


def group(items):
    cat = TEXTS[items[0][1]]["cat"]
    cols = 2 if len(items) == 4 else min(3, len(items))
    return {"type": "column", "gap": "s", "children": [
        {"type": "row", "gap": "s", "align": "center", "children": [
            say(cat["zh"], cat["en"], size="s", weight="bold", tone="gold"),
            say(f"{len(items)} 项", f"{len(items)} pacts", size="xs", tone="muted"),
        ]},
        {"type": "grid", "cols": cols, "gap": "s",
         "children": [tile(idx, key, diff) for idx, key, diff in items]},
    ]}


def detail_panel(rules):
    icons, titles, rule_texts, breaches, exempts, defers, tips = [], [], [], [], [], [], []
    for i, (key, _, _) in enumerate(rules, 1):
        rec = TEXTS[key]
        cond = vis("pick", i)
        rule_en = rec["rule"]["en"]
        icons.append({"type": "icon", "item": ICONS[key], "size": "m", "visibleIf": cond})
        titles.append({"type": "text", "text": rec["name"], "size": "l", "weight": "bold",
                       "tone": "gold", "visibleIf": cond})
        rule_texts.append(say(rec["rule"]["zh"], rule_en[0].upper() + rule_en[1:],
                              weight="bold", visibleIf=cond))
        breaches.append(say(rec["breach"]["zh"], rec["breach"]["en"], size="s", visibleIf=cond))
        if "exempt" in rec:
            exempts.append(say(rec["exempt"]["zh"], rec["exempt"]["en"], size="s", visibleIf=cond))
        if "defer" in rec:
            defers.append(say(rec["defer"]["zh"], rec["defer"]["en"], size="s", visibleIf=cond))
        tips.append(say(rec["tip"]["zh"], rec["tip"]["en"], size="s", tone="muted", visibleIf=cond))

    diff_badges = [
        {"type": "badge", "tone": tone, "text": t(f"{zh} · {mult}", f"{en} · {mult}"), "visibleIf": vis("diff", d)}
        for d, (zh, en, tone, mult) in enumerate(DIFFS, 1)
    ]
    diff_stars = [
        say("★" * d, "★" * d, size="s", tone="accent", visibleIf=vis("diff", d))
        for d in range(1, 5)
    ]

    def label_badge(label):
        zh, en, tone = LABELS[label]
        return {"type": "badge", "tone": tone, "text": t(zh, en)}

    return {
        "type": "column", "basis": "third", "gap": "m", "pad": "m",
        "bg": "sunken", "border": "rim", "radius": "m",
        "children": [
            {"type": "row", "gap": "m", "align": "center", "children": [
                *icons,
                {"type": "column", "gap": "s", "basis": "grow", "children": [
                    *titles,
                    {"type": "row", "gap": "s", "align": "center", "children": [*diff_badges, *diff_stars]},
                ]},
            ]},
            {"type": "column", "gap": "s", "pad": "s", "bg": "seal", "border": "rim", "radius": "s",
             "children": rule_texts},
            {"type": "divider"},
            {"type": "column", "gap": "s", "children": [label_badge("breach"), *breaches]},
            {"type": "column", "gap": "s", "visibleIf": vis("defer", 0),
             "children": [label_badge("exempt"), *exempts]},
            {"type": "column", "gap": "s", "visibleIf": vis("defer", 1),
             "children": [label_badge("defer"), *defers]},
            {"type": "column", "gap": "s", "pad": "s", "bg": "card", "border": "line", "radius": "s",
             "children": [label_badge("tip"), *tips]},
        ],
    }


def rules_card(meta, rule, bg="card", border="line"):
    tone, zh_tag, en_tag = meta
    zh_title, en_title, zh_body, en_body = rule
    return {
        "type": "column", "gap": "s", "pad": "m", "bg": bg, "border": border, "radius": "m",
        "children": [
            {"type": "row", "gap": "s", "align": "center", "children": [
                say(zh_title, en_title, size="l", weight="bold", tone=tone),
                {"type": "spacer"},
                {"type": "badge", "tone": tone, "text": t(zh_tag, en_tag)},
            ]},
            say(zh_body, en_body.strip(), size="s"),
        ],
    }


def footer_bar(rules):
    selected_names = [
        {"type": "text", "text": TEXTS[key]["name"], "weight": "bold", "visibleIf": vis("pick", i)}
        for i, (key, _, _) in enumerate(rules, 1)
    ]
    selected_diffs = [
        {"type": "badge", "tone": tone, "text": t(f"{zh} {mult}", f"{en} {mult}"), "visibleIf": vis("diff", d)}
        for d, (zh, en, tone, mult) in enumerate(DIFFS, 1)
    ]
    return {
        "type": "row", "gap": "m", "align": "center", "pad": "s",
        "bg": "sunken", "border": "line", "radius": "m",
        "children": [
            {"type": "badge", "tone": "accent", "text": t("当前已选", "Selected")},
            *selected_names,
            *selected_diffs,
            {"type": "spacer"},
            say("灾变前可随时换约或放弃", "Free to switch or drop before disaster", size="xs", tone="muted"),
            {"type": "button", "id": "later", "tone": "muted", "text": t("暂不立约", "Not now"), "action": {"do": "script"}},
            {"type": "button", "id": "sign", "tone": "good", "text": t("立约", "Sign"), "action": {"do": "script"}},
        ],
    }


def by_category(rules):
    groups = []
    for idx, (key, category, value) in enumerate(rules, 1):
        if not groups or groups[-1][0] != category:
            groups.append((category, []))
        groups[-1][1].append((idx, key, int(value)))
    for _, items in groups:
        items.sort(key=lambda item: item[2])
    return groups


def build():
    source = CONTRACTS.read_text(encoding="utf-8-sig")
    rules = re.findall(r'\{ "([a-z_]+)", "([a-z]+)", (\d), "(?:eod|instant)"', source)
    groups = by_category(rules)
    return {
        "key": "pact_sign",
        "title": t("挑战契约", "Challenge Pacts"),
        "size": "xl",
        "theme": THEME,
        "palette": PALETTE,
        "script": "pact.windows",
        "root": {"type": "column", "gap": "m", "children": [
            {"type": "tabs", "tabs": [
                {"title": t("选契约", "Choose a Pact"), "children": [
                    {"type": "row", "gap": "m", "align": "start", "children": [
                        {"type": "column", "basis": "twoThirds", "gap": "m",
                         "children": [group(items) for _, items in groups]},
                        detail_panel(rules),
                    ]},
                ]},
                {"title": t("奖惩说明", "Rewards & Penalties"), "children": [
                    {"type": "row", "gap": "s", "align": "center", "pad": "s",
                     "bg": "seal", "border": "rim", "radius": "m", "children": [
                         {"type": "badge", "tone": "accent", "text": t("通用规则", "Shared Rules")},
                         say("十五条契约共用这一套奖惩；难度只把数字按倍率放大或缩小。",
                             "All fifteen pacts share these rewards and penalties; difficulty only scales the numbers.",
                             size="s", basis="grow"),
                     ]},
                    {"type": "grid", "cols": 2, "gap": "m",
                     "children": [rules_card(meta, rule) for meta, rule in zip(RULE_META[:4], RULES[:4])]},
                    rules_card(RULE_META[4], RULES[4], bg="danger", border="danger_rim"),
                ]},
            ]},
            footer_bar(rules),
        ]},
    }


def main():
    window = build()
    path = DATA / "pact_sign.json"
    path.write_text(json.dumps({"windows": [window]}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"GEN_SIGN_OK {counted(window['root'])} components")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
