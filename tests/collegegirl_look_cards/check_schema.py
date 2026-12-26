import json
import sys
from pathlib import Path

import jsonschema

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MOD = ROOT / "mods" / "collegegirl_look_cards"
GUIDE = Path(r"E:\SteamLibrary\steamapps\common\Survival Log\Mods\_Guide")


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main():
    schemas = GUIDE / "schema"
    targets = [(MOD / "mod.json", load(schemas / "mod.schema.json"))]
    content = load(schemas / "content.schema.json")
    targets += [(path, content) for path in sorted((MOD / "data").glob("*.json"))]
    errors = []
    for path, schema in targets:
        validator = jsonschema.Draft7Validator(schema)
        for error in sorted(validator.iter_errors(load(path)), key=lambda e: list(e.path)):
            errors.append(f"{path.relative_to(ROOT)}: {list(error.path)} {error.message}")
    if errors:
        print("\n".join(errors))
        print(f"SCHEMA_FAIL {len(errors)}")
        return 1
    print(f"SCHEMA_OK {len(targets)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
