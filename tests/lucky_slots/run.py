import json
import sys
from pathlib import Path

from lupa import lua52

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MOD_SCRIPTS = ROOT / "mods" / "lucky_slots" / "scripts"
DATA_DIR = ROOT / "mods" / "lucky_slots" / "data"
SANDBOX = ROOT / "tests" / "challenge_pact" / "sandbox.lua"
ENV = HERE / "env.lua"


def read_text(path: str) -> str:
    try:
        return Path(path).read_text(encoding="utf-8-sig")
    except OSError as error:
        raise lua52.LuaError(f"找不到文件: {path}") from error


def to_lua(runtime, value):
    if isinstance(value, dict):
        return runtime.table_from({key: to_lua(runtime, item) for key, item in value.items()})
    if isinstance(value, list):
        return runtime.table_from([to_lua(runtime, item) for item in value])
    return value


def data_blocks():
    merged = {}
    for path in sorted(DATA_DIR.glob("*.json")):
        for name, entries in json.loads(read_text(str(path))).items():
            merged[name] = merged.get(name, []) + entries
    return merged


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    tests = sorted(HERE.glob("test_*.lua"))
    if not tests:
        print("no tests found")
        return 1
    sandbox_globals = {
        "readfile": read_text,
        "mod_scripts": MOD_SCRIPTS.as_posix(),
        "fixture_scripts": (ROOT / "tests" / "challenge_pact" / "fixtures").as_posix(),
    }
    passed = failed = 0
    for test in tests:
        runtime = lua52.LuaRuntime()
        env = runtime.globals()
        env["data_blocks"] = to_lua(runtime, data_blocks())
        for key, value in sandbox_globals.items():
            env[key] = value
        try:
            if SANDBOX.exists():
                runtime.execute(read_text(str(SANDBOX)))
            env["check_canvas_ops"] = runtime.eval("function()\n" + read_text(str(HERE / "ops_check.lua")) + "\nend")()
            runtime.execute(read_text(str(ENV)))
            runtime.execute(read_text(str(test)))
            print(f"PASS {test.name} ({env['assertions']} assertions)")
            passed += 1
        except (lua52.LuaError, OSError) as error:
            reason = str(error).strip().splitlines()[0][:300]
            print(f"FAIL {test.name}: {reason}")
            failed += 1
    print(f"{passed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
