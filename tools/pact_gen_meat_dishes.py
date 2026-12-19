import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUIDE = Path(r"E:\SteamLibrary\steamapps\common\Survival Log\Mods\_Guide")
OUT = ROOT / "mods" / "challenge_pact" / "scripts" / "pact" / "meat_dishes.lua"
MEAT = {2, 4}


def load(name):
    return json.loads((GUIDE / "data" / name).read_text(encoding="utf-8-sig"))


def main():
    items = {item["id"]: item for item in load("OfficialItems.json")["items"]}

    def sub(item_id):
        return items.get(item_id, {}).get("subCategory")

    dishes = set()
    for recipe in load("OfficialCooking.json")["recipes"]:
        ingredients = recipe.get("ingredients") or []
        if not any(sub(i["id"]) in MEAT for i in ingredients):
            continue
        for product in recipe["products"].values():
            if sub(product["id"]) not in MEAT:
                dishes.add(product["id"])
    lines = ["return {"]
    lines += [f"  [{dish_id}] = true," for dish_id in sorted(dishes)]
    lines.append("}")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"MEAT_DISHES {len(dishes)}")


if __name__ == "__main__":
    main()
