# 香槟千金 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**目标：** 把「大学生选人卡」Mod 扩成「香槟千金」人设：四条永久特质、开局数值与物资、五幕 46 个剧情事件、手机线、终章换心，全部只对这张卡生效。

**做法：** 开局部分用 Lua 脚本在 `game_start` 和之后的整点按标签分步做；剧情、短信、对话全是数据文件。测试沿用挑战契约的沙盒，脚本逻辑在沙盒里测，数据用 Python 对照官方数据测。

**技术栈：** 官方格式 Mod（`format` 23、`api` 7）、Lua 5.2、JSON；测试用 `uv run --no-project --with lupa`（Lua 5.2 沙盒）和 `jsonschema`（离线 schema）。

**依据：** `docs/champagne_heiress/champagne-heiress-spec.md`（决策记录 `champagne-heiress-adr.md`）。执行者两份都要读。

## 全局约束

- `mod.json` 的 `id`（`com.local.survivallog.collegegirl_look_cards`）、卡的 `key`（`evening_dress`）、`storyOf`（`neighborgirl`）、`workshopItem`（`"3858166437"`）不变。
- 所有 key 以 `heiress_` 开头（只有两个计数器 `tough`、`escape` 例外：它们是本 Mod 自成一套的名字，不会和别的 Mod 撞名，拼写由数据检查钉住）；中英文本都要写；飘字和台词的 key 在脚本里写成字面量。
- Lua 5.2：没有 `//`、位运算、`io`、`os`、`load`。每个 Lua 模块不超过 500 行。不写注释。
- 所有文件 UTF-8 无 BOM。
- 官方每次事件调用的上限，沙盒都会查，超了报错：加删 Buff 合计 3 次；`attr.add` 5 次、单次 ±50（生命 −20 起）、同一项一次累计 ±50、只收整数；`inv.add` 合计 20 次，带 `drop` 的 5 次、每次不超过 20 件；`tag.add` 与 `tag.remove` 合计 8 次；`counter` 写 8 次；`hint.show` 3 次；`talk.say` 2 句；`contact.meet` 3 次；`sms.send` 3 条。
- 每个脚本处理函数第一步判断 `Id.is_heiress()`，不是这张卡就返回。
- 只在 `game_start` 初始化；已有 `heiress_init` 标签时第 0 步跳过。
- 文案：事件和对话用第二人称「你」，飘字用「她」；事件正文 40 到 150 字；选项按钮不超过 12 个字。文案要兼容「项链已经不在」和「香槟已经喝光」。
- 测试沙盒直接用 `tests/challenge_pact/sandbox.lua`，不复制、不挪动、不改它。本计划只往 `tests/collegegirl_look_cards/` 加文件。
- 三件专属物品第一版不写 `icon`。
- 提交检查点：用户规则是只在明确要求时提交，各任务的提交步骤一律跳过，除非用户当场要求。不建分支，不建 worktree。
- 官方校验要关着游戏跑。

命令简写：

- Lua 测试：`uv run --no-project --with lupa python tests/collegegirl_look_cards/run.py`
- 数据检查：`uv run --no-project python tests/collegegirl_look_cards/test_data.py`
- 事件检查：`uv run --no-project python tests/collegegirl_look_cards/test_events.py`
- 对话检查：`uv run --no-project python tests/collegegirl_look_cards/test_dialogues.py`
- 离线 schema：`uv run --no-project --with jsonschema python tests/collegegirl_look_cards/check_schema.py`
- 官方校验：`powershell -NoProfile -ExecutionPolicy Bypass -File tools\validate.ps1 -ModFolder collegegirl_look_cards`

## 文件结构

```
mods/collegegirl_look_cards/
  mod.json                      改：format 23、api 7、名字、简介
  data/cards.json               改：卡名、简介、背景
  data/heiress_buffs.json       新：7 条 Buff
  data/heiress_items.json       新：3 件物品、7 条飘字和台词
  data/heiress_contacts.json    新：2 位联系人、11 条短信
  data/heiress_events.json      新：46 个事件
  data/heiress_dialogues.json   新：2 组灾前对话
  scripts/main.lua              新：订阅事件，加载时挂同步用的定时器
  scripts/heiress/id.lua        新：判断是不是这张卡
  scripts/heiress/diag.lua      新：日志开关
  scripts/heiress/pack.lua      新：三步发放的清单
  scripts/heiress/calib.lua     新：数值校准
  scripts/heiress/init.lua      新：第 0 到 2 步和校准的调度
  scripts/heiress/sync.lua      新：邻居状态同步、项链交易识别
  scripts/heiress/actions.lua   新：收获、制作、剧情开始的计数
  scripts/heiress/finale.lua    新：终章结算
tests/collegegirl_look_cards/
  run.py、env.lua、sandbox 复用    新：运行器和环境扩展
  test_*.lua                    新：沙盒里的脚本逻辑测试
  test_data.py、test_events.py、test_dialogues.py、check_schema.py 新：数据检查，按数据块分文件，每个不超过 300 行
docs/champagne_heiress/manual-checks.md   新：进游戏实测清单
```

## 审查重点

spec 暗含、但最容易伤到玩家的五种情况。每一条都有任务用测试钉住：

1. 主角不是这张卡，或是这张卡的旧档（没有 `game_start`）：任何处理函数都不能挂 Buff、发东西、发短信。钉在 Task 8、Task 10、Task 11。
2. `game_start` 发了两次（翻回本轮第一页）：不能重复发礼包。钉在 Task 8。
3. 开局背包是满的：100 件材料和专属物品一件都不能丢，全部掉到脚边。钉在 Task 6。
4. 倍率把心态一次扣过头、数值带小数、上限还没生效就开始补：分多次逼近，6 次封顶，`attr.add` 只收整数。钉在 Task 7、Task 8。
5. 终章时身上已经是「结痂的心」（带记忆的一轮）：旧的两条都要去掉，加删合计正好 3 次。钉在 Task 10。

---

### Task 1: 测试运行器与环境扩展

**Files:**
- Create: `tests/collegegirl_look_cards/run.py`
- Create: `tests/collegegirl_look_cards/env.lua`
- Test: `tests/collegegirl_look_cards/test_env.lua`

**Interfaces:**
- Consumes：`tests/challenge_pact/sandbox.lua` 提供的 `reset()`、`reset_writes()`、`fire(name, e)`、`reload_main()`、`stub`、`called(name)`、`eq`、`deep`、`DATA.get(block, ref)`。
- Produces（后面的测试都用）：
  - `run.py`：`MOD_SCRIPTS` 指向 `mods/collegegirl_look_cards/scripts`，`DATA_DIR` 指向它的 `data`，`SANDBOX` 指向 `tests/challenge_pact/sandbox.lua`，`ENV` 指向 `tests/collegegirl_look_cards/env.lua`。每个 `test_*.lua` 新建一个运行时，依次执行沙盒、`env.lua`、测试文件。输出和退出码同挑战契约的运行器。
  - `stub.protagonist`：默认 `"workingboy"`，`reset()` 之后恢复默认，同时清空 `stub.met`、`stub.sms`。`player.protagonist()` 返回它。
  - `contact.meet(ref)`：`ref` 要是 `DATA.get("contacts", ref)` 找得到的 `contact:<key>`，否则报错 `contact: not declared: <ref>`；一次事件最多 3 次，超了报错 `contact limit 3`；记 `stub.met[key] = true`；返回 `true`。
  - `sms.send(ref)`：同样查 `DATA.get("messages", ref)`；报错 `sms: not declared: <ref>`、`sms limit 3`；记 `stub.sms[key] = true`；返回 `true`。
  - 给沙盒的接口加上官方上限，超了报错：`inv.add` 合计 20 次（`inv limit 20`），带 `drop` 的 5 次（`inv drop limit 5`）且每次 `n` 不超过 20（`inv drop max 20`）；`tag.add` 与 `tag.remove` 合计 8 次（`tag limit 8`）；`counter.add` 与 `counter.set` 合计 8 次（`counter limit 8`）；`talk.say` 2 句（`talk limit 2`）。次数先数，再调沙盒原来的实现。两个记录器都走沙盒的记录，测试用 `called("contact.meet")`、`called("sms.send")` 查。
  - `tag.add`、`tag.remove` 的调用也记进沙盒的调用记录，事件内外都记，`called("tag.add")` 的第一项参数是标签名。沙盒自己不记这两个，Task 9 的测试要数它。
  - 上限按「一次事件调用」算：每次 `fire` 开始时清零。

- [ ] **Step 1: 写失败的测试** `tests/collegegirl_look_cards/test_env.lua`

```lua
eq(player.protagonist(), "workingboy", "默认不是这张卡")
stub.protagonist = "card:evening_dress"
eq(player.protagonist(), "card:evening_dress", "可以切成这张卡")
reset(); eq(stub.protagonist, "workingboy", "reset 之后恢复默认")

event.on("hour_start", function()
  for _ = 1, 15 do inv.add(20004, 1) end
  for _ = 1, 5 do inv.add(20004, 2, { drop = true }) end
end)
eq(pcall(fire, "hour_start", {}), true, "15 次不带、5 次带 drop，正好到上限")

reset()
event.on("hour_start", function()
  for _ = 1, 16 do inv.add(20004, 1) end
  for _ = 1, 5 do inv.add(20004, 1, { drop = true }) end
end)
local ok, err = pcall(fire, "hour_start", {})
eq(ok, false, "21 次报错"); eq(tostring(err):find("inv limit 20", 1, true) ~= nil, true, "报的是总次数")

reset()
event.on("hour_start", function() inv.add(20004, 21, { drop = true }) end)
ok, err = pcall(fire, "hour_start", {})
eq(tostring(err):find("inv drop max 20", 1, true) ~= nil, true, "带 drop 一次最多 20 件")

reset()
event.on("hour_start", function() for _ = 1, 6 do inv.add(20004, 1, { drop = true }) end end)
ok, err = pcall(fire, "hour_start", {})
eq(tostring(err):find("inv drop limit 5", 1, true) ~= nil, true, "带 drop 的最多 5 次")

reset()
event.on("hour_start", function() for _ = 1, 9 do tag.add("t") end end)
ok, err = pcall(fire, "hour_start", {})
eq(tostring(err):find("tag limit 8", 1, true) ~= nil, true, "tag 一次最多 8 次")

reset()
event.on("hour_start", function() for _ = 1, 9 do counter.add("c", 1) end end)
ok, err = pcall(fire, "hour_start", {})
eq(tostring(err):find("counter limit 8", 1, true) ~= nil, true, "counter 一次最多 8 次")

eq(pcall(contact.meet, "contact:nope"), false, "没声明的联系人报错")
eq(pcall(sms.send, "sms:nope"), false, "没声明的短信报错")

reset()
stub.met.before, stub.sms.before = true, true
reset()
tag.add("sample")
eq(called("tag.add")[1][1], "sample", "tag.add 记进调用记录")
eq(next(stub.met), nil, "reset 之后 stub.met 是空的"); eq(next(stub.sms), nil, "reset 之后 stub.sms 是空的")
```

- [ ] **Step 2: 跑一遍确认失败**

Run: Lua 测试
Expected: `FAIL test_env.lua`，原因是 `player.protagonist()` 一直返回 `"workingboy"`。

- [ ] **Step 3: 写运行器和 `env.lua`**

`run.py` 照挑战契约的 `tests/challenge_pact/run.py` 写，只改 Interfaces 里的四个路径，并在沙盒之后多执行一个 `ENV`。

`env.lua` 按 Interfaces 写。`contact.meet`、`sms.send` 的 key 从 `ref` 里冒号后面那段取。包装沙盒接口时先把原函数存成局部变量。

- [ ] **Step 4: 跑到通过**

Run: Lua 测试
Expected: `PASS test_env.lua` 和 `1 passed, 0 failed`

- [ ] **Step 5: 提交检查点**（按全局约束，用户要求时才提交）

---

### Task 2: mod.json 与卡

**Files:**
- Modify: `mods/collegegirl_look_cards/mod.json`
- Modify: `mods/collegegirl_look_cards/data/cards.json`
- Create: `tests/collegegirl_look_cards/test_data.py`
- Create: `tests/collegegirl_look_cards/check_schema.py`
- Test: `tests/collegegirl_look_cards/test_data.py`

**Interfaces:**
- Produces（后面的数据检查复用这些，事件和对话的检查各自另成一个文件，免得这个文件超过 300 行）：常量 `MOD`、`GUIDE`、`CARD`；函数 `load(path)`、`blocks()`（把 `data/*.json` 的同名块合并）、`main()`（出错打印 `DATA_FAIL <原因>` 每行一条、退出码 1；通过打印 `DATA_OK`、退出码 0）。

- [ ] **Step 1: 写失败的检查** `tests/collegegirl_look_cards/test_data.py`

```python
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
    if (mod.get("format"), mod.get("api")) != (23, 7):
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


def main():
    problems = []
    data = blocks()
    check_mod(problems.append)
    check_cards(problems.append, data.get("characterCards", []))
    if problems:
        print("\n".join(f"DATA_FAIL {problem}" for problem in problems))
        return 1
    print("DATA_OK")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
```

- [ ] **Step 2: 跑一遍确认失败**

Run: 数据检查
Expected: 两行以上的 `DATA_FAIL`，其中有 `mod.json 的 format/api 是 12/None` 和 `卡名是 …`。

- [ ] **Step 3: 改 `mod.json`**

```json
{
  "format": 23,
  "api": 7,
  "id": "com.local.survivallog.collegegirl_look_cards",
  "version": "2.0.0",
  "name": { "zh": "香槟千金·大学生选人卡", "en": "Champagne Heiress: College Girl Card" },
  "author": "Night",
  "description": { "zh": "<下面的中文>", "en": "<对照中文写英文，不超过 1000 字符>" },
  "tags": ["Balance"],
  "workshopItem": "3858166437"
}
```

中文简介原文：

```
在选人页给大学生加一张「香槟千金」卡：自己的名字、立绘和 3D 模型，还有完整的玩法。
四条永久特质：饱腹、精力、生命上限各 +45 左右，精力消耗减半，心态又脆又难恢复。开局后陆续到账 100 件加固材料、5 瓶香槟、珍珠项链和黑卡。一条从灾变当天讲到第 49 天的五幕支线，结局按你的选择换掉「玻璃心」。手机里有妈妈和陈伯两位联系人。
以大学生的经历为底，主线与原版相同，成绩记在原版大学生名下。只在这张卡开的局里生效，原版大学生不受影响；更新前用这张卡开的存档不补发。
含脚本：会改主角属性、加删本 Mod 的 Buff、往背包和脚边放本 Mod 的道具和官方材料、结识本 Mod 的联系人并发短信。玩家自制，与游戏官方无关。
```

- [ ] **Step 4: 改 `data/cards.json`**

只动 `name`、`summary`、`description` 三个字段，`key`、`storyOf`、`portrait`、`model` 不动。

- `name`：`{ "zh": "香槟千金", "en": "Champagne Heiress" }`
- `summary`：`{ "zh": "钱不是问题的留学生，心是。", "en": "Has everything but the nerve for the end of the world." }`
- `description` 的中文原文如下，英文对照着写：

```
林家做香槟和酒店生意，她是被捧在手心养大的独生女：马术、网球、家庭医生、营养师，什么都要最好的。来这边念园艺，一半因为真喜欢，一半因为家里那座温室。
灾变前夜，她穿着香槟色晚礼裙站在自家品牌的慈善晚宴上。凌晨的电话再也打不通，裙子上还沾着彩带。
她不缺钱，家里的管家陈伯会想办法把东西送进来。她缺的是一颗扛得住末日的心：从小到大，没人教过她怎么面对「不行」。
以大学生的经历为底，主线剧情与原版相同。
```

- [ ] **Step 5: 写 `check_schema.py`**

照抄 `tests/challenge_pact/check_schema.py`，只把 `MOD` 改成 `ROOT / "mods" / "collegegirl_look_cards"`。

- [ ] **Step 6: 跑到通过**

Run: 数据检查
Expected: `DATA_OK`

Run: 离线 schema
Expected: `SCHEMA_OK 2`

- [ ] **Step 7: 提交检查点**（按全局约束，用户要求时才提交）

---

### Task 3: 七条 Buff

**Files:**
- Create: `mods/collegegirl_look_cards/data/heiress_buffs.json`
- Modify: `tests/collegegirl_look_cards/test_data.py`
- Test: `tests/collegegirl_look_cards/test_data.py` 的 `check_buffs`

**Interfaces:**
- Produces（数据）：`buffs` 块 7 条，key 见下表。Task 4 的香槟引用 `buff:heiress_tipsy`，Task 8、Task 10 的脚本引用另外 6 条。

- [ ] **Step 1: 写失败的检查**：在 `test_data.py` 里加常量和函数，并在 `main()` 里调用 `check_buffs(problems.append, data.get("buffs", []))`

```python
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
```

- [ ] **Step 2: 跑一遍确认失败**

Run: 数据检查
Expected: `DATA_FAIL Buff 的键不对：多了 []，少了 […]

- [ ] **Step 3: 写 `data/heiress_buffs.json`**

一个 `buffs` 块，7 条，字段照 `BUFFS`。每条写 `name`、`desc` 的中英文。描述写清楚效果，玻璃心的描述要点明「夜里更糟」。

- [ ] **Step 4: 跑到通过**

Run: 数据检查 → `DATA_OK`；离线 schema → `SCHEMA_OK 3`

- [ ] **Step 5: 提交检查点**（按全局约束，用户要求时才提交）

---

### Task 4: 三件专属物品与飘字

**Files:**
- Create: `mods/collegegirl_look_cards/data/heiress_items.json`
- Modify: `tests/collegegirl_look_cards/test_data.py`
- Test: `test_data.py` 的 `check_items`、`check_texts`

**Interfaces:**
- Produces（数据）：`items` 块 3 件；`texts` 块 7 条。沙盒的 `hint.show`、`talk.say` 会按 `texts` 查 key，Task 6 的 `pack.lua` 引用三件物品。

- [ ] **Step 1: 写失败的检查**：加下面的常量和函数，`main()` 里调用 `check_items(problems.append, data.get("items", []))` 和 `check_texts(problems.append, data.get("texts", []))`

```python
ITEMS = {
    "heiress_champagne": {"kind": "food", "subCategory": 10, "appearanceOf": 2156, "useTimes": 1,
                          "shelfLifeDays": 360, "price": 400, "food": {"morale": 60},
                          "addBuffs": ["buff:heiress_tipsy"]},
    "heiress_pearls": {"kind": "material", "appearanceOf": 20105, "price": 1000, "tradable": True, "shreddable": False},
    "heiress_blackcard": {"kind": "material", "appearanceOf": 20374, "price": 1000, "tradable": True, "shreddable": False},
}
TEXTS = ["heiress_hint_pack", "heiress_hint_memory", "heiress_hint_grown", "heiress_hint_scarred",
         "heiress_talk_riot", "heiress_hint_diy_h", "heiress_hint_diy_c"]


def check_items(fail, items):
    by_key = {item["key"]: item for item in items}
    if by_key.keys() != ITEMS.keys():
        fail(f"物品的键不对：多了 {sorted(set(by_key) - set(ITEMS))}，少了 {sorted(set(ITEMS) - set(by_key))}")
    for key, want in ITEMS.items():
        item = by_key.get(key) or {}
        for field, value in want.items():
            if item.get(field) != value:
                fail(f"{key} 的 {field} 是 {item.get(field)}")
        if "icon" in item:
            fail(f"{key} 现在不该写 icon")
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
```

- [ ] **Step 2: 跑一遍确认失败**

Run: 数据检查
Expected: `DATA_FAIL 物品的键不对…` 和 `DATA_FAIL 飘字的键不对…`

- [ ] **Step 3: 写 `data/heiress_items.json`**

`items` 块：香槟、妈妈的珍珠项链、黑卡，字段照 `ITEMS`，名称和描述写中英文。香槟的描述带一句「爸爸说过，留到最值得庆祝的那天再开」；黑卡的描述写明「现在只是一块塑料」。不写 `icon`。

`texts` 块 7 条，中文原文如下，英文对照着写：

| key | 中文 |
|---|---|
| `heiress_hint_pack` | 门口堆着陈伯连夜送来的行李箱。 |
| `heiress_hint_memory` | 这一次，她知道会发生什么。 |
| `heiress_hint_grown` | 有什么东西在她心里长出来了。 |
| `heiress_hint_scarred` | 伤口结了痂。碰到还会疼，但不再裂开。 |
| `heiress_talk_riot` | 陈伯说，今晚别出门。 |
| `heiress_hint_diy_h` | 自己种出来的东西，闻起来不一样。 |
| `heiress_hint_diy_c` | 原来手是这么用的。 |

- [ ] **Step 4: 跑到通过**

Run: 数据检查 → `DATA_OK`；离线 schema → `SCHEMA_OK 4`

- [ ] **Step 5: 提交检查点**（按全局约束，用户要求时才提交）

---

### Task 5: 联系人与短信

**Files:**
- Create: `mods/collegegirl_look_cards/data/heiress_contacts.json`
- Modify: `tests/collegegirl_look_cards/test_data.py`
- Test: `test_data.py` 的 `check_contacts`

**Interfaces:**
- Produces（数据）：`contacts` 块 2 位、`messages` 块 11 条。沙盒的 `contact.meet`、`sms.send` 按它们查 key，所以 Task 8 之前必须有这个文件。

- [ ] **Step 1: 写失败的检查**：加下面的常量和函数，`main()` 里调用 `check_contacts(problems.append, data.get("contacts", []), data.get("messages", []))`

```python
CONTACTS = {"heiress_mom": "妈妈", "heiress_steward": "陈伯"}
MOM, UNCLE = "contact:heiress_mom", "contact:heiress_steward"
SMS_FROM = {
    "heiress_sms_steward_intro": UNCLE, "heiress_sms_mom_intro": MOM, "heiress_sms_mom_worried": MOM,
    "heiress_sms_steward_pack1": UNCLE, "heiress_sms_steward_pack2": UNCLE,
    "heiress_sms_steward_pack3": UNCLE, "heiress_sms_steward_pack4": UNCLE,
    "heiress_sms_mom_reply": MOM, "heiress_sms_steward_route": UNCLE,
    "heiress_sms_mom_letter": MOM, "heiress_sms_steward_sorry": UNCLE,
}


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
    if by_key.get("heiress_sms_mom_letter", {}).get("event") != "heiress_mom_letter":
        fail("妈妈的信没有挂在事件 heiress_mom_letter 上")
```

- [ ] **Step 2: 跑一遍确认失败**

Run: 数据检查
Expected: `DATA_FAIL 联系人的键不对：[]` 和 `DATA_FAIL 短信的键不对…`

- [ ] **Step 3: 写 `data/heiress_contacts.json`**

- `contacts`：妈妈、陈伯。各带不超过 20 条 `history`。妈妈的记录是晚宴前催她回国的争吵，末尾妈妈先低头；陈伯的记录是机票、礼服、安保安排，顺带交代她在读园艺、家里有温室。
- `messages`：10 条普通短信加 1 条事件短信，共 11 条，`from` 照 `SMS_FROM`，正文中英文。中文原文：

| key | 中文 |
|---|---|
| `heiress_sms_steward_intro` | 小姐，钱在那边换不成东西了，我给您送东西。东西放在门口了，今晚别出门。 |
| `heiress_sms_mom_intro` | 宝贝，电话怎么打不通？看到回我。 |
| `heiress_sms_mom_worried` | 新闻说你们那边出事了。你没事吧？回我一个字也好。 |
| `heiress_sms_steward_pack1` | 都安排好了。老爷吩咐，您缺什么就写单子。 |
| `heiress_sms_steward_pack2` | 路上不太平，东西少了些。单子上的酒没有，先欠着。 |
| `heiress_sms_steward_pack3` | 老爷把海边的房子卖了。小姐，东西还够吗？ |
| `heiress_sms_steward_pack4` | 这次只凑到这些。 |
| `heiress_sms_mom_reply` | 妈妈在。宝贝，妈妈在。 |
| `heiress_sms_steward_route` | 老爷把能变的都变成了东西。这条路，快断了。 |
| `heiress_sms_mom_letter` | 一封长信，150 字左右，末尾是「别等我们，好好活。」。这条写 `"event": "heiress_mom_letter"` |
| `heiress_sms_steward_sorry` | 小姐，对不起。 |

- [ ] **Step 4: 跑到通过**

Run: 数据检查 → `DATA_OK`；离线 schema → `SCHEMA_OK 5`

- [ ] **Step 5: 提交检查点**（按全局约束，用户要求时才提交）

---

### Task 6: 判断主角与三步发放

**Files:**
- Create: `mods/collegegirl_look_cards/scripts/heiress/id.lua`
- Create: `mods/collegegirl_look_cards/scripts/heiress/diag.lua`
- Create: `mods/collegegirl_look_cards/scripts/heiress/pack.lua`
- Modify: `tests/collegegirl_look_cards/test_data.py`
- Test: `tests/collegegirl_look_cards/test_pack.lua`

**Interfaces:**
- Produces（脚本）：
  - `heiress.id`：`I.CARD = "card:evening_dress"`；`I.is_heiress() -> boolean`。
  - `heiress.diag`：`D.on = false`；`D.log(name, ...)`，`D.on` 为真时打印 `"[heiress] " .. name`。照 `pact/diag.lua` 写。
  - `heiress.pack`：`P.OPENING`、`P.SECOND`、`P.LAST` 三张表，每项是 `{ 物品引用或官方 ID, 件数 }`；`P.give_opening() -> number`、`P.give_second() -> number`、`P.give_last() -> number`，各把自己那张表里的每一项用 `inv.add(物品, 件数, { drop = true })` 发出去，返回给出的总件数。

| 表 | 内容 |
|---|---|
| `P.OPENING` | 香槟 5、项链 1、黑卡 1、铁皮 20004 ×10、木板 20106 ×10 |
| `P.SECOND` | 铁丝 20104 ×10、电器元件 20210 ×10、碳纤维板 20378 ×10、门板修补材料 20300 ×10、窗户修补材料 20301 ×10 |
| `P.LAST` | 万能加固件 20310 ×10、强化加固件 20311 ×10、钢化玻璃 20312 ×10 |

- [ ] **Step 1: 写失败的测试** `tests/collegegirl_look_cards/test_pack.lua`

```lua
local Id = require("heiress.id")
local P = require("heiress.pack")
local CARD = "card:evening_dress"

eq(Id.is_heiress(), false, "默认主角不是这张卡")
stub.protagonist = CARD
eq(Id.is_heiress(), true, "是这张卡")

local function give(fn)
  reset(); stub.protagonist = CARD
  local n
  event.on("hour_start", function() n = fn() end)
  fire("hour_start", {})
  return n, called("inv.add")
end

local n, add = give(P.give_opening)
eq(n, 27, "开局一步共 27 件"); eq(#add, 5, "一次事件 5 次")
for i = 1, 5 do eq(add[i][3].drop, true, "都带 drop") end
deep({ add[1][1], add[1][2] }, { "item:heiress_champagne", 5 }, "香槟 5 瓶")
deep({ add[2][1], add[2][2] }, { "item:heiress_pearls", 1 }, "项链")
deep({ add[3][1], add[3][2] }, { "item:heiress_blackcard", 1 }, "黑卡")
deep({ add[4][1], add[4][2] }, { 20004, 10 }, "铁皮 10")
deep({ add[5][1], add[5][2] }, { 20106, 10 }, "木板 10")

n, add = give(P.give_second)
eq(n, 50, "第二步 50 件")
deep({ add[1][1], add[2][1], add[3][1], add[4][1], add[5][1] }, { 20104, 20210, 20378, 20300, 20301 }, "第二步材料")

n, add = give(P.give_last)
eq(n, 30, "第三步 30 件")
deep({ add[1][1], add[2][1], add[3][1] }, { 20310, 20311, 20312 }, "第三步材料")

reset(); stub.protagonist = CARD; stub.bag_space = 0
event.on("hour_start", function() P.give_opening() end)
fire("hour_start", {})
eq(#stub.ground, 27, "背包是满的：27 件全掉在脚边，一件不丢")
eq(#stub.bag, 0, "背包里没放进去")
```

- [ ] **Step 2: 跑一遍确认失败**

Run: Lua 测试
Expected: `FAIL test_pack.lua`，原因是找不到模块 `heiress.id`。

- [ ] **Step 3: 写三个模块**

`id.lua`：`I.is_heiress()` 就是 `player.protagonist() == I.CARD`。`pack.lua` 里把三张表放进一张顺序表，三个发放函数共用一个私有的发放循环。

- [ ] **Step 4: 加材料白名单检查**

在 `test_data.py` 里加下面的函数，`main()` 里调用 `check_materials(problems.append)`：

```python
PACK_MATERIALS = {20004, 20106, 20104, 20210, 20378, 20300, 20301, 20310, 20311, 20312}


def check_materials(fail):
    rows = (GUIDE / "Appendix_Whitelists.md").read_text(encoding="utf-8").split("## 7. ")[0].split("## 6. ")[1]
    allowed = {int(m.group(1)) for m in re.finditer(r"^\|\s*(\d+)\s*\|.*\|\s*✔\s*\|\s*$", rows, re.M)}
    source = (MOD / "scripts" / "heiress" / "pack.lua").read_text(encoding="utf-8-sig")
    used = {int(m.group(1)) for m in re.finditer(r"\{\s*(\d{4,6}),\s*10\s*\}", source)}
    if used != PACK_MATERIALS:
        fail(f"pack.lua 里的材料不对：{sorted(used)}")
    if used - allowed:
        fail(f"这些材料不在官方白名单的配方产物里：{sorted(used - allowed)}")
```

Run: 数据检查
Expected: `DATA_OK`

- [ ] **Step 5: 跑到通过**

Run: Lua 测试
Expected: `PASS test_pack.lua` 和 `2 passed, 0 failed`

- [ ] **Step 6: 提交检查点**（按全局约束，用户要求时才提交）

---

### Task 7: 数值校准

**Files:**
- Create: `mods/collegegirl_look_cards/scripts/heiress/calib.lua`
- Test: `tests/collegegirl_look_cards/test_calib.lua`

**Interfaces:**
- Produces（脚本，Task 8 用）：`heiress.calib`
  - `C.STATS = { "morale", "satiety", "stamina", "vitality" }`、`C.TARGET_MORALE = 50`、`C.TOLERANCE = 3`、`C.CAP_SLACK = 2`、`C.MAX_PASSES = 6`
  - `C.delta(stat, cur, cap) -> integer`：目标是 `stat == "morale"` 时 50，否则 `cap`。差值夹在单次范围内（心态、饱腹、精力 ±50，生命 −20 到 +50），向零取整，绝对值不足 1 时返回 0。
  - `C.done(vals, caps) -> boolean`：`vals`、`caps` 是以属性名为键的表。心态在 47 到 53 之间，其余三项都不低于上限减 2。
  - `C.read() -> vals, caps`：用 `attr.get`、`attr.max` 读主角的四项。
  - `C.pass() -> boolean`：对四项各算一次 `delta`，不为 0 的调一次 `attr.add`；再读一次，返回 `C.done`。

- [ ] **Step 1: 写失败的测试** `tests/collegegirl_look_cards/test_calib.lua`

```lua
local C = require("heiress.calib")
local CARD = "card:evening_dress"

eq(C.delta("morale", 120, 120), -50, "目标是 50 不是上限，单次最多 -50")
eq(C.delta("morale", 30, 80), 20, "低于目标往上调")
eq(C.delta("morale", 50.4, 80), 0, "差不足 1 不动")
eq(C.delta("morale", 92.6, 100), -42, "负的小数向零取整")
eq(C.delta("satiety", 100.4, 145), 44, "正的小数向零取整")
eq(C.delta("satiety", 100, 160), 50, "其余补到上限，单次最多 +50")
eq(C.delta("vitality", 140, 100), -20, "生命单次最多 -20")

local caps = { satiety = 145, stamina = 145, vitality = 145 }
eq(C.done({ morale = 53, satiety = 143, stamina = 145, vitality = 145 }, caps), true, "心态 53、饱腹差 2 算到位")
eq(C.done({ morale = 54, satiety = 145, stamina = 145, vitality = 145 }, caps), false, "心态 54 没到位")
eq(C.done({ morale = 50, satiety = 142, stamina = 145, vitality = 145 }, caps), false, "饱腹差 3 没到位")

local passed
local function scenario(rate)
  reset(); stub.protagonist = CARD
  stub.caps = { satiety = 145, morale = 80, stamina = 145, vitality = 145 }
  stub.attrs = { satiety = 100, morale = 100, stamina = 100, vitality = 100 }
  stub.attr_rate.morale = rate
  passed = nil
  event.on("hour_start", function() passed = C.pass() end)
end

scenario(1)
fire("hour_start", {})
eq(passed, true, "倍率是 1：一步到位"); eq(#called("attr.add"), 4, "四项各调一次")
eq(stub.attrs.morale, 50, "心态到位"); eq(stub.attrs.satiety, 145, "饱腹补到上限")

scenario(1.2)
fire("hour_start", {})
eq(passed, false, "倍率把心态扣过头，没到位"); eq(stub.attrs.morale, 40, "-50 乘 1.2")
reset_writes()
fire("hour_start", {})
eq(passed, true, "第二次补到位"); eq(stub.attrs.morale, 52, "+10 乘 1.2"); eq(#called("attr.add"), 1, "第二次只调心态")
```

- [ ] **Step 2: 跑一遍确认失败**

Run: Lua 测试
Expected: `FAIL test_calib.lua`，原因是找不到模块 `heiress.calib`。

- [ ] **Step 3: 写 `calib.lua`**

按 Interfaces 写。向零取整：正数用 `math.floor`，负数用 `math.ceil`。

- [ ] **Step 4: 跑到通过**

Run: Lua 测试
Expected: `PASS test_calib.lua` 和 `3 passed, 0 failed`

- [ ] **Step 5: 提交检查点**（按全局约束，用户要求时才提交）

---

### Task 8: 初始化

**Files:**
- Create: `mods/collegegirl_look_cards/scripts/heiress/init.lua`
- Test: `tests/collegegirl_look_cards/test_init.lua`

**Interfaces:**
- Consumes：`heiress.id` 的 `Id.is_heiress()`；`heiress.pack` 的 `P.give_opening()`、`P.give_second()`、`P.give_last()`；`heiress.calib` 的 `C.delta`、`C.pass`、`C.MAX_PASSES`。
- Produces（脚本，Task 11 接线）：
  - `Init.on_game_start()`：第 0 步。
  - `Init.on_hour_start()`：第 1、2 步和校准。
  - 写的标签：`heiress`、`heiress_init`、`heiress_t4`、`heiress_drops_done`、`heiress_filled`；写的计数器 `heiress_fill_pass`。

- [ ] **Step 1: 写失败的测试** `tests/collegegirl_look_cards/test_init.lua`

```lua
local Init = require("heiress.init")
local CARD = "card:evening_dress"

local function boot(turn, reason, memory)
  reset(); stub.protagonist = CARD
  if memory then tag.add("save:heiress_finale") end
  event.on("game_start", function() Init.on_game_start() end)
  event.on("hour_start", function() Init.on_hour_start() end)
  fire("game_start", { turn = turn, reason = reason })
end

reset()
event.on("game_start", function() Init.on_game_start() end)
fire("game_start", { turn = 0, reason = "new" })
eq(#called("buff.add"), 0, "不是这张卡：不挂特质"); eq(#called("inv.add"), 0, "不发东西")
eq(#called("sms.send"), 0, "不发短信"); eq(tag.has("heiress"), false, "不打标签")

boot(0, "new")
eq(tag.has("heiress"), true); eq(tag.has("heiress_init"), true)
local b = called("buff.add")
deep({ b[1][2], b[2][2], b[3][2] }, { "buff:heiress_fine_food", "buff:heiress_horsemanship", "buff:heiress_glass_heart" }, "三条特质")
eq(#called("inv.add"), 5, "专属物品和 20 件材料"); eq(called("inv.add")[4][1], 20004)
eq(#called("attr.add"), 1, "只调心态"); eq(stub.attrs.morale, 50, "心态 80 调到 50")
deep({ called("contact.meet")[1][1], called("contact.meet")[2][1] }, { "contact:heiress_mom", "contact:heiress_steward" }, "结识两位")
deep({ called("sms.send")[1][1], called("sms.send")[2][1] }, { "sms:heiress_sms_steward_intro", "sms:heiress_sms_mom_intro" }, "两条开场短信")
eq(#stub.hints, 1); eq(stub.hints[1][1], "heiress_hint_pack")

reset_writes()
fire("game_start", { turn = 0, reason = "new" })
eq(#called("inv.add"), 0, "已有 heiress_init 时不重复发"); eq(#called("buff.add"), 0)

boot(1, "rebirth", true)
eq(called("buff.add")[3][2], "buff:heiress_scarred_heart", "带记忆的局挂结痂的心")
eq(stub.hints[2][1], "heiress_hint_memory", "多一句轮回记忆")

reset(); stub.protagonist = CARD; counter.set("heiress_fill_pass", 6)
event.on("game_start", function() Init.on_game_start() end)
fire("game_start", { turn = 1, reason = "rebirth" })
eq(counter.get("heiress_fill_pass"), 0, "新一轮从头校准")

boot(0, "new")
stub.caps = { satiety = 130, morale = 80, stamina = 130, vitality = 130 }
stub.attrs.satiety, stub.attrs.stamina, stub.attrs.vitality = 100, 100, 100
reset_writes()
fire("hour_start", { day = 0, hour = 1 })
eq(called("buff.add")[1][2], "buff:heiress_family_doctor", "第 1 步挂家庭医生")
eq(#called("inv.add"), 5, "第 1 步发 50 件材料"); eq(called("inv.add")[1][1], 20104)
eq(#called("attr.add"), 0, "挂第四条的那一步不校准"); eq(tag.has("heiress_t4"), true)
stub.caps = { satiety = 145, morale = 80, stamina = 145, vitality = 145 }
reset_writes()
fire("hour_start", { day = 0, hour = 2 })
eq(#called("inv.add"), 3, "第 2 步发剩下 30 件"); eq(called("inv.add")[1][1], 20310)
eq(#called("attr.add"), 3, "心态已在 50，只补三项"); eq(stub.attrs.satiety, 145, "补到上限")
eq(tag.has("heiress_drops_done"), true); eq(tag.has("heiress_filled"), true, "一步到位就标记完成")
reset_writes()
fire("hour_start", { day = 0, hour = 3 })
eq(#called("attr.add"), 0, "完成后不再动"); eq(#called("inv.add"), 0)

boot(0, "new")
stub.caps = { satiety = 145, morale = 80, stamina = 145, vitality = 145 }
stub.attr_rate.satiety = 0
fire("hour_start", { day = 0, hour = 1 })
reset_writes()
for hour = 2, 6 do fire("hour_start", { day = 0, hour = hour }) end
eq(tag.has("heiress_filled"), false, "校准 5 次没到位先不封顶")
fire("hour_start", { day = 0, hour = 7 })
eq(tag.has("heiress_filled"), true, "做满 6 次封顶"); eq(counter.get("heiress_fill_pass"), 6)

reset(); stub.protagonist = CARD
event.on("hour_start", function() Init.on_hour_start() end)
fire("hour_start", { day = 20, hour = 9 })
eq(#called("inv.add"), 0, "旧档：没有开局就什么都不发"); eq(#called("buff.add"), 0)

reset()
event.on("hour_start", function() Init.on_hour_start() end)
fire("hour_start", { day = 0, hour = 1 })
eq(#called("inv.add"), 0, "不是这张卡：整点什么都不做")
```

- [ ] **Step 2: 跑一遍确认失败**

Run: Lua 测试
Expected: `FAIL test_init.lua`，原因是找不到模块 `heiress.init`。

- [ ] **Step 3: 写 `init.lua`**

`Init.on_game_start()`：不是这张卡，或已有 `heiress_init`，就返回。否则按顺序做：加 `heiress`、`heiress_init`，把计数器 `heiress_fill_pass` 设成 0；挂锦衣玉食、常年马术，第三条按有没有 `save:heiress_finale` 选玻璃心或结痂的心；心态用 `C.delta("morale", 当前, 上限)` 调一次；`P.give_opening()`；结识妈妈、陈伯；发两条开场短信；飘字 `heiress_hint_pack`，带记忆的再飘 `heiress_hint_memory`。

`Init.on_hour_start()`：不是这张卡，或没有 `heiress_init`，或已有 `heiress_filled`，就返回。没有 `heiress_t4` 时：挂家庭医生、`P.give_second()`、加 `heiress_t4`，然后返回。否则：没有 `heiress_drops_done` 就 `P.give_last()` 并加标签；`counter.add("heiress_fill_pass", 1)`；`C.pass()` 为真或计数器到 `C.MAX_PASSES` 时加 `heiress_filled`。

- [ ] **Step 4: 跑到通过**

Run: Lua 测试
Expected: `PASS test_init.lua` 和 `4 passed, 0 failed`

- [ ] **Step 5: 提交检查点**（按全局约束，用户要求时才提交）

---

### Task 9: 邻居状态同步与项链交易

**Files:**
- Create: `mods/collegegirl_look_cards/scripts/heiress/sync.lua`
- Test: `tests/collegegirl_look_cards/test_sync.lua`

**Interfaces:**
- Consumes：`Id.is_heiress()`。
- Produces（脚本，Task 11 接线；Task 12、13 的事件条件读这两个标签）：
  - `S.sync()`：有 `official:TAG_COMPANION_MAN_DEAD` 时加 `heiress_neighbor_gone`；有 `official:COMPANION_AFFINITY_LV2` 或 `LV3` 时加 `heiress_neighbor_close`。已有的不重复加。
  - `S.on_trade(e)`：`e.items_out` 里有 `item:heiress_pearls` 时加 `heiress_pearls_traded`。
  - `tag.add` 的参数一律写成字面量，Task 13 的数据检查靠正则找它们。

- [ ] **Step 1: 写失败的测试** `tests/collegegirl_look_cards/test_sync.lua`

```lua
local S = require("heiress.sync")
local CARD = "card:evening_dress"

local function plugged()
  reset(); stub.protagonist = CARD
  event.on("hour_start", function() S.sync() end)
  event.on("trade_done", function(e) S.on_trade(e) end)
end

plugged()
fire("hour_start", {})
eq(tag.has("heiress_neighbor_gone"), false, "官方标签没有就不加")
tag.add("official:TAG_COMPANION_MAN_DEAD"); tag.add("official:COMPANION_AFFINITY_LV3")
reset_writes()
fire("hour_start", {})
eq(tag.has("heiress_neighbor_gone"), true); eq(tag.has("heiress_neighbor_close"), true, "三级也算")
eq(#called("tag.add"), 2)
fire("hour_start", {})
eq(#called("tag.add"), 2, "已有的不重复加")

plugged()
fire("trade_done", { kind = "stranger", items_out = { { item = 2115, count = 2 }, { item = "item:heiress_pearls", count = 1 } } })
eq(tag.has("heiress_pearls_traded"), true, "项链被拿去交易")
plugged()
fire("trade_done", { kind = "stranger", items_out = { { item = "item:heiress_blackcard", count = 1 } } })
eq(tag.has("heiress_pearls_traded"), false, "别的物品不算")

reset()
event.on("hour_start", function() S.sync() end)
tag.add("official:TAG_COMPANION_MAN_DEAD")
reset_writes()
fire("hour_start", {})
eq(#called("tag.add"), 0, "不是这张卡不同步")

reset()
event.on("trade_done", function(e) S.on_trade(e) end)
fire("trade_done", { kind = "stranger", items_out = { { item = "item:heiress_pearls", count = 1 } } })
eq(tag.has("heiress_pearls_traded"), false, "不是这张卡：项链交易不记")
```

- [ ] **Step 2: 跑一遍确认失败**

Run: Lua 测试
Expected: `FAIL test_sync.lua`，原因是找不到模块 `heiress.sync`。

- [ ] **Step 3: 写 `sync.lua`，跑到通过**

Run: Lua 测试
Expected: `PASS test_sync.lua` 和 `5 passed, 0 failed`

- [ ] **Step 4: 提交检查点**（按全局约束，用户要求时才提交）

---

### Task 10: 行为计数与终章结算

**Files:**
- Create: `mods/collegegirl_look_cards/scripts/heiress/actions.lua`
- Create: `mods/collegegirl_look_cards/scripts/heiress/finale.lua`
- Test: `tests/collegegirl_look_cards/test_actions.lua`、`tests/collegegirl_look_cards/test_finale.lua`

**Interfaces:**
- Consumes：`Id.is_heiress()`。
- Produces（脚本，Task 11 接线；事件数据里的 `"script": "heiress.finale"` 指向 `finale.lua`）：
  - `heiress.actions`：`A.DIY_CRAFTS = 2`；`A.on_harvest(e)`、`A.on_craft(e)`、`A.on_story_fire(e)`。
  - `heiress.finale`：`F.THRESHOLD = 5`；`F.on_result(e)`。
  - 写的标签：`heiress_first_harvest`、`heiress_diy_open`、`heiress_diy_h1`、`heiress_diy_c2`、`heiress_finale_done`、`save:heiress_finale`。写的计数器 `heiress_crafts`。

- [ ] **Step 1: 写失败的测试** `tests/collegegirl_look_cards/test_actions.lua`

```lua
local A = require("heiress.actions")
local CARD = "card:evening_dress"

reset(); stub.protagonist = CARD
event.on("plant_harvest", function(e) A.on_harvest(e) end)
event.on("craft_done", function(e) A.on_craft(e) end)
event.on("story_fire", function(e) A.on_story_fire(e) end)

fire("plant_harvest", { by = "robot" })
eq(tag.has("heiress_first_harvest"), false, "机器人收的不算")
fire("plant_harvest", { by = "player" })
eq(tag.has("heiress_first_harvest"), true); eq(tag.has("heiress_diy_h1"), false, "任务还没开")
fire("craft_done", { success = true })
eq(counter.get("heiress_crafts"), 0, "任务没开不数")
fire("story_fire", { event = "event:heiress_afterparty" })
eq(tag.has("heiress_diy_open"), false, "别的事件不开任务")
fire("story_fire", { event = "event:heiress_diy" })
eq(tag.has("heiress_diy_open"), true)
fire("plant_harvest", { by = "player" })
eq(tag.has("heiress_diy_h1"), true); eq(stub.hints[#stub.hints][1], "heiress_hint_diy_h")
fire("craft_done", { success = false })
eq(counter.get("heiress_crafts"), 0, "失败的不数")
fire("craft_done", { success = true })
fire("craft_done", { success = true })
eq(tag.has("heiress_diy_c2"), true); eq(stub.hints[#stub.hints][1], "heiress_hint_diy_c")
fire("craft_done", { success = true })
eq(counter.get("heiress_crafts"), 2, "够了就不再数")

reset()
event.on("plant_harvest", function(e) A.on_harvest(e) end)
fire("plant_harvest", { by = "player" })
eq(tag.has("heiress_first_harvest"), false, "不是这张卡不记")

reset()
event.on("craft_done", function(e) A.on_craft(e) end)
event.on("story_fire", function(e) A.on_story_fire(e) end)
tag.add("heiress_diy_open")
fire("craft_done", { success = true })
eq(counter.get("heiress_crafts"), 0, "不是这张卡：制作不数")
tag.remove("heiress_diy_open")
fire("story_fire", { event = "event:heiress_diy" })
eq(tag.has("heiress_diy_open"), false, "不是这张卡：不开任务")

reset(); stub.protagonist = CARD
event.on("plant_harvest", function(e) A.on_harvest(e) end)
tag.add("heiress_first_harvest"); tag.add("heiress_diy_open"); tag.add("heiress_diy_h1")
fire("plant_harvest", { by = "player" })
eq(#stub.hints, 0, "已经有 heiress_diy_h1 就不再飘字")
```

- [ ] **Step 2: 写失败的测试** `tests/collegegirl_look_cards/test_finale.lua`

```lua
local F = require("heiress.finale")
local CARD = "card:evening_dress"
local GLASS, SCARRED, GROWN = "buff:heiress_glass_heart", "buff:heiress_scarred_heart", "buff:heiress_grown_heart"

local function settle(tough, buffs, card)
  reset()
  if card ~= false then stub.protagonist = CARD end
  stub.buffs = buffs
  counter.set("tough", tough)
  event.on("story_done", function() F.on_result({ event = "event:heiress_finale_keep" }) end)
  fire("story_done", {})
end

settle(5, { [GLASS] = true })
eq(stub.buffs[GLASS], nil, "玻璃心去掉"); eq(stub.buffs[GROWN], true, "坚韧够，长出来的心")
eq(#called("buff.add") + #called("buff.remove"), 3, "加删合计正好 3 次")
eq(tag.has("heiress_finale_done"), true); eq(tag.has("save:heiress_finale"), true, "跨轮回标签")
eq(stub.hints[1][1], "heiress_hint_grown")

settle(4, { [GLASS] = true })
eq(stub.buffs[SCARRED], true, "坚韧不够，结痂的心"); eq(stub.hints[1][1], "heiress_hint_scarred")

settle(5, { [SCARRED] = true })
eq(stub.buffs[SCARRED], nil, "带记忆的一轮：旧的结痂的心也去掉"); eq(stub.buffs[GROWN], true)

settle(4, { [SCARRED] = true })
eq(stub.buffs[SCARRED], true, "带记忆、坚韧不够：结痂的心原样留着"); eq(stub.buffs[GROWN], nil)
eq(#called("buff.add") + #called("buff.remove"), 1, "不先删再挂同一条")

settle(5, { [GLASS] = true }, false)
eq(#called("buff.add"), 0, "不是这张卡：不换心"); eq(tag.has("heiress_finale_done"), false)
```

- [ ] **Step 3: 跑一遍确认失败**

Run: Lua 测试
Expected: `FAIL test_actions.lua` 和 `FAIL test_finale.lua`，原因是找不到模块。

- [ ] **Step 4: 写两个模块**

`actions.lua`：
- `A.on_harvest(e)`：不是这张卡，或 `e.by ~= "player"`，就返回。没有 `heiress_first_harvest` 就加上。有 `heiress_diy_open` 而没有 `heiress_diy_h1` 时加上，并飘字 `heiress_hint_diy_h`。
- `A.on_craft(e)`：不是这张卡，或没有 `heiress_diy_open`，或已有 `heiress_diy_c2`，或 `e.success` 不为真，就返回。`counter.add("heiress_crafts", 1)` 到 `A.DIY_CRAFTS` 时加 `heiress_diy_c2`，并飘字 `heiress_hint_diy_c`。
- `A.on_story_fire(e)`：`e.event == "event:heiress_diy"` 且是这张卡时加 `heiress_diy_open`。

`finale.lua` 的 `F.on_result(e)`：不是这张卡就返回。去掉玻璃心（身上没有也没关系）。`counter.get("tough") >= F.THRESHOLD` 时去掉结痂的心、挂长出来的心；否则身上没有结痂的心才挂它，已经有了就原样留着，不要先删再挂同一条（官方手册写 `buff.remove` 要过一两次更新才真正去掉，删了马上挂同一条可能被一起带走）。三条路径加删 Buff 都不超过 3 次。加 `heiress_finale_done`、`save:heiress_finale`。飘字两条分支各写一句，key 用字面量。

- [ ] **Step 5: 跑到通过**

Run: Lua 测试
Expected: 两个 `PASS` 和 `7 passed, 0 failed`

- [ ] **Step 6: 提交检查点**（按全局约束，用户要求时才提交）

---

### Task 11: 入口接线

**Files:**
- Create: `mods/collegegirl_look_cards/scripts/main.lua`
- Test: `tests/collegegirl_look_cards/test_main.lua`

**Interfaces:**
- Consumes：Task 8 的 `Init.on_game_start()`、`Init.on_hour_start()`；Task 9 的 `S.sync()`、`S.on_trade(e)`；Task 10 的 `A.on_harvest(e)`、`A.on_craft(e)`、`A.on_story_fire(e)`；`heiress.diag` 的 `D.log`。
- Produces：`main.lua` 订阅 `game_start`、`hour_start`、`riot_start`、`plant_harvest`、`craft_done`、`story_fire`、`trade_done`、`timer`，最后 `return M`（`M` 是空表，写法同挑战契约的入口）。官方规定加载阶段不能写标签，所以加载时不直接调 `S.sync()`，改为挂一个定时器 `time.after(1, "heiress_sync")`；收到 `timer` 事件且 `e.tag == "heiress_sync"` 时调 `S.sync()`。

- [ ] **Step 1: 写失败的测试** `tests/collegegirl_look_cards/test_main.lua`

```lua
local CARD = "card:evening_dress"

reset(); stub.protagonist = CARD; reload_main()
fire("game_start", { turn = 0, reason = "new" })
eq(tag.has("heiress_init"), true, "接线：开局初始化"); eq(#called("sms.send"), 2, "两条开场短信")
fire("hour_start", { day = 0, hour = 1 })
eq(tag.has("heiress_t4"), true, "接线：整点推进")

reset(); stub.protagonist = CARD; stub.day = 20; reload_main()
fire("hour_start", { day = 20, hour = 9 })
eq(#called("inv.add"), 0, "旧档：没有开局就什么都不发"); eq(#called("buff.add"), 0)

reset(); stub.protagonist = CARD; tag.add("heiress"); reload_main()
fire("riot_start", {})
eq(stub.hints[1][1], "heiress_talk_riot", "骚乱开始时说一句")
event.on("riot_start", function() talk.say("heiress_talk_riot") end)
fire("riot_start", {})
event.on("riot_start", function() talk.say("heiress_talk_riot") end)
local ok, err = pcall(fire, "riot_start", {})
eq(tostring(err):find("talk limit 2", 1, true) ~= nil, true, "talk.say 一次事件最多 2 句")

reset(); stub.protagonist = CARD; reload_main()
fire("riot_start", {})
eq(#stub.hints, 0, "旧档不说话")

reset(); reload_main(); fire("riot_start", {})
eq(#stub.hints, 0, "不是这张卡不说话")

reset(); stub.protagonist = CARD; tag.add("official:COMPANION_AFFINITY_LV2"); reload_main()
eq(tag.has("heiress_neighbor_close"), false, "加载阶段不写标签")
eq(called("time.after")[1][1], 1, "加载时挂一个定时器"); eq(called("time.after")[1][2], "heiress_sync")
fire("timer", { tag = "heiress_sync" })
eq(tag.has("heiress_neighbor_close"), true, "定时器到点后同步一次")
fire("trade_done", { kind = "stranger", items_out = { { item = "item:heiress_pearls", count = 1 } } })
eq(tag.has("heiress_pearls_traded"), true, "接线：项链被拿去交易")
fire("plant_harvest", { by = "player" })
eq(tag.has("heiress_first_harvest"), true, "接线：第一次收获")
fire("story_fire", { event = "event:heiress_diy" })
eq(tag.has("heiress_diy_open"), true, "接线：剧情开始")
fire("craft_done", { success = true })
eq(counter.get("heiress_crafts"), 1, "接线：制作")
tag.add("official:TAG_COMPANION_MAN_DEAD")
fire("hour_start", { day = 5, hour = 9 })
eq(tag.has("heiress_neighbor_gone"), true, "接线：整点同步邻居状态")
```

- [ ] **Step 2: 跑一遍确认失败**

Run: Lua 测试
Expected: `FAIL test_main.lua`，原因是 `require("main")` 找不到 `main.lua`。

- [ ] **Step 3: 写 `main.lua`，跑到通过**

每个处理函数都是一行调对应模块的函数；`game_start` 里先 `D.log("game_start", e.turn, e.reason)`；`riot_start` 的处理函数是 `if not Id.is_heiress() or not tag.has("heiress") then return end`，再 `talk.say("heiress_talk_riot")`（骚乱时她说一句，主角是这张卡并且有 `heiress` 标签才说；没有对应的模块，所以写在入口里）。加载阶段只做两件官方允许的事：订阅事件、挂定时器。不要在加载阶段调任何会写东西的函数（`S.sync()` 会写标签，官方规定加载阶段写标签会报错，入口脚本报错后整个 Mod 的脚本本局停用）。

Run: Lua 测试
Expected: `PASS test_main.lua` 和 `8 passed, 0 failed`

- [ ] **Step 4: 提交检查点**（按全局约束，用户要求时才提交）

---

### Task 12: 剧情事件 第一至三幕

**Files:**
- Create: `mods/collegegirl_look_cards/data/heiress_events.json`
- Create: `tests/collegegirl_look_cards/test_events.py`
- Test: `test_events.py` 的 `check_events`

**Interfaces:**
- Consumes：Task 4 的物品 key、Task 3 的 Buff key、Task 5 的短信 key、Task 8 到 Task 10 的脚本（`heiress` 标签由脚本打，短信的开场两条由脚本发）。复用 `test_data.py` 的 `CARD`、`MOD`、`GUIDE`、`load`、`blocks`（`from test_data import …`，同一个目录下直接 import）。
- Produces（数据）：`events` 块 38 个事件（本任务写完第一至三幕；Task 13 往同一个文件追加 8 个）。
- Produces（检查）：`test_events.py` 自己有 `main()`（调 `check_events(problems.append, blocks())`，出错打印 `EVENTS_FAIL <原因>` 每行一条、退出码 1；通过打印 `EVENTS_OK`、退出码 0）和脚本入口（写法同 `test_data.py` 末尾）。

- [ ] **Step 1: 写失败的检查**：新建 `test_events.py`，顶部是 `import re`、`import sys`、`from test_data import CARD, MOD, GUIDE, load, blocks`，然后是下面的常量和函数，末尾是 Interfaces 说的 `main()` 和脚本入口。`check_events` 末尾先只认第一至三幕的 38 个事件，Task 13 会把那一行换成 46 个

```python
CH = "item:heiress_champagne"
OFFICIAL = {item["id"] for item in load(GUIDE / "data" / "OfficialItems.json")["items"]}
DIMS = ("satiety", "morale", "stamina", "vitality")
OFFICIAL_TAGS = {"official:TAG_COMPANION_ACTIVATE", "official:TAG_COMPANION_MAN_DEAD", "official:RAIN_ACTIVE"}
OPTION_TEXTS = {
    "heiress_gown_case": ["剪两条做绷带", "一条都不剪"],
    "heiress_neighbor_sandbags": ["让陈伯多送一份", "我自己都顾不上"],
    "heiress_rainy_night": ["开一瓶香槟", "忍着", "给妈妈发消息"],
    "heiress_mirror": ["这才是我", "我不认识她"],
    "heiress_dark_door": ["替他把门关好", "装作不知道"],
    "heiress_mom_letter": ["回一句：我很好", "写一封长信"],
    "heiress_pearls": ["换物资", "留着"],
}
PEARLS = {"items": [{"item": "item:heiress_pearls", "count": 1}]}
NEED_CHAMPAGNE = {"items": [{"item": CH, "count": 1}]}
EXPECT1 = {
    "heiress_afterparty": ((1, 1, 8, 12), {"giveItems": [2409] * 3 + [2402] * 2 + [2115] * 2,
                                           "sms": ["heiress_sms_mom_worried"]}),
    "heiress_gown_cut": (None, {"giveItems": [2400, 2400], "counter": {"key": "tough", "add": 1}}),
    "heiress_gown_kept": (None, {"attributes": {"morale": 5}, "counter": {"key": "escape", "add": 1}}),
    "heiress_share_on": (None, {"addTags": ["heiress_share_on"]}),
    "heiress_share_off": (None, {"attributes": {"morale": 5}}),
    "heiress_rain_drink": (None, {"takeItems": [CH], "addBuffs": ["buff:heiress_tipsy"], "attributes": {"morale": 50}}),
    "heiress_rain_endure": (None, {"attributes": {"morale": -8}, "counter": {"key": "tough", "add": 1}}),
    "heiress_rain_mom": (None, {"sms": ["heiress_sms_mom_reply"], "attributes": {"morale": 3}}),
    "heiress_mirror_accept": (None, {"counter": {"key": "tough", "add": 1}}),
    "heiress_mirror_deny": (None, {"attributes": {"morale": -5}, "counter": {"key": "escape", "add": 1}}),
    "heiress_first_bloom": (None, {"attributes": {"morale": 10}, "counter": {"key": "tough", "add": 1}}),
    "heiress_dark_close": (None, {"attributes": {"morale": -10}}),
    "heiress_dark_ignore": (None, {"attributes": {"morale": -5}, "counter": {"key": "escape", "add": 1}}),
    "heiress_last_route": ((24, 24, None, None), {"attributes": {"morale": -10},
                                                  "sms": ["heiress_sms_steward_route"], "addTags": ["heiress_route_cut"]}),
    "heiress_mom_short": (None, {"attributes": {"morale": 5}, "addTags": ["heiress_mom_gone"]}),
    "heiress_mom_long": (None, {"attributes": {"morale": -5}, "addTags": ["heiress_mom_gone"]}),
    "heiress_pearls_sold": (None, {"takeItems": ["item:heiress_pearls"],
                                   "giveItems": [2401] * 2 + [2405] * 3 + [2115] * 8 + [2123] * 3 + [2101] * 4,
                                   "addTags": ["heiress_pearls_sold"]}),
    "heiress_pearls_kept": (None, {"attributes": {"morale": -5}, "addTags": ["heiress_pearls_kept"]}),
    "heiress_empty_parcel": ((31, 31, None, None), {"attributes": {"morale": -10},
                                                    "sms": ["heiress_sms_steward_sorry"], "addTags": ["heiress_steward_gone"]}),
}
PACKS = {
    4: ([2915, 2401] + [2115] * 6 + [2123] * 4 + [2111] * 2 + [2539] + [2409] * 3, "heiress_sms_steward_pack1"),
    9: ([2401] + [2402] * 2 + [2115] * 5 + [2123] * 3 + [2146] * 2 + [2101] * 2, "heiress_sms_steward_pack2"),
    14: ([2401] + [2405] * 2 + [2169] * 2 + [2115] * 4 + [2101] * 3, "heiress_sms_steward_pack3"),
    18: ([2115] * 3 + [2409] * 2 + [2402], "heiress_sms_steward_pack4"),
}
PART1 = set(EXPECT1) | set(OPTION_TEXTS) | {f"heiress_pack{num}{suffix}" for num in range(1, len(PACKS) + 1) for suffix in ("", "_shared", "_lost")}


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
    for num, (n, (plain, sms_key)) in enumerate(PACKS.items(), 1):
        shared = plain.copy()
        shared.remove(2115)
        for suffix, items, field in (("", plain, "tagsNone"), ("_shared", shared, "tagsAll"), ("_lost", plain, "tagsAll")):
            key = f"heiress_pack{num}{suffix}"
            event = by_key.get(key, {})
            trig, reward = event.get("trigger", {}), event.get("rewards", {})
            cond = trig.get("conditions", {})
            if (trig.get("dayMin"), trig.get("dayMax")) != (n, n):
                fail(f"{key} 的天数不对")
            if "heiress_share_on" not in cond.get(field, []):
                fail(f"{key} 没有按分享与否互斥")
            if suffix and "heiress_neighbor_gone" not in cond.get("tagsNone" if suffix == "_shared" else "tagsAll", []):
                fail(f"{key} 没有按对门的人是否还在分流")
            if reward.get("giveItems") != items or reward.get("sms") != [sms_key]:
                fail(f"{key} 的物资或短信不对")
    rain = by_key.get("heiress_rainy_night", {})
    trig = rain.get("trigger", {})
    got = (trig.get("dayMin"), trig.get("hourMin"), trig.get("hourMax"), trig.get("repeat"), trig.get("recheck"), trig.get("conditions", {}).get("tagsAll"))
    if got != (6, 19, 23, {"cooldownDays": 3}, True, ["heiress", "official:RAIN_ACTIVE"]):
        fail(f"雨夜的触发条件是 {got}")
    requires = [option.get("requires") for option in rain.get("options", [])]
    if requires != [NEED_CHAMPAGNE, None, {"tagsNone": ["heiress_mom_gone", "heiress_steward_gone"]}]:
        fail(f"雨夜的选项条件是 {requires}")
    for key, tags, day_min, day_max in (("heiress_neighbor_sandbags", "official:TAG_COMPANION_ACTIVATE", 1, None),
                                        ("heiress_dark_door", "official:TAG_COMPANION_MAN_DEAD", 1, None),
                                        ("heiress_first_bloom", "heiress_first_harvest", 1, None),
                                        ("heiress_mirror", None, 12, 12), ("heiress_gown_case", None, 2, 2),
                                        ("heiress_mom_letter", None, 26, 26), ("heiress_pearls", None, 28, 28)):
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
    tough = {event["key"]: reward["counter"]["add"] for event in events for reward in rewards_of(event)
             if reward.get("counter", {}).get("key") == "tough"}
    want_tough = {"heiress_gown_cut": 1, "heiress_rain_endure": 1, "heiress_mirror_accept": 1, "heiress_first_bloom": 1}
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
    if set(by_key) != PART1:
        fail(f"事件的键不对：多了 {sorted(set(by_key) - PART1)}，少了 {sorted(PART1 - set(by_key))}")
```

- [ ] **Step 2: 跑一遍确认失败**

Run: 事件检查
Expected: `EVENTS_FAIL 雨夜的触发条件是 …` 一类的多条失败。

- [ ] **Step 3: 写 `heiress_events.json` 的第一至三幕**

一个 `events` 块，38 个事件：key 是 `PART1` 里的那些。时机、条件、选项、奖励照 spec 的「剧情事件」三张表和上面的 `EXPECT1`、`PACKS`、`OPTION_TEXTS`。通用写法：

- 每个带 `trigger` 的事件都写 `"protagonists": ["card:evening_dress"]`，条件里都有 `heiress` 标签，`chance` 都是 1。
- 选择型事件不写 `rewards`；每个选项指向一个不写 `trigger` 的结果型事件，奖励写在结果事件上。
- `name`、`desc` 中英文都写。`desc` 的中文照 spec「内容」列的那句话展开成 40 到 150 字，第二人称「你」。
- 插图：`heiress_mirror` 借 51725，`heiress_first_bloom` 借 51707，`heiress_rainy_night` 借 52725。其余不写 `illustrationOf`。
- `heiress_rainy_night` 的 `trigger` 写 `"hourMin": 19, "hourMax": 23`，只在夜里出。
- 四个包裹各有三个版本，同一天只出一个：
  - `heiress_pack<N>`（没分享过）：条件 `tagsAll: ["heiress"]`、`tagsNone: ["heiress_share_on"]`。
  - `heiress_pack<N>_shared`（分享过，对门的人还在）：条件 `tagsAll: ["heiress", "heiress_share_on"]`、`tagsNone: ["heiress_neighbor_gone"]`。正文多一句「多出来的一份挂在了对门的门把上」，午餐肉罐头少 1 个。
  - `heiress_pack<N>_lost`（分享过，对门的人已经不在了）：条件 `tagsAll: ["heiress", "heiress_share_on", "heiress_neighbor_gone"]`。物资和普通版一样，正文多一句对门的门把空着、多出来的一份收了回来。
- `heiress_mom_letter` 的选项是「回一句：我很好」和「写一封长信」，两个结果事件都加 `heiress_mom_gone`。

- [ ] **Step 4: 跑到通过**

Run: 事件检查 → `EVENTS_OK`；数据检查 → `DATA_OK`；离线 schema → `SCHEMA_OK 6`

- [ ] **Step 5: 提交检查点**（按全局约束，用户要求时才提交）

---

### Task 13: 剧情事件 第四、五幕

**Files:**
- Modify: `mods/collegegirl_look_cards/data/heiress_events.json`
- Modify: `tests/collegegirl_look_cards/test_events.py`
- Test: `test_events.py` 的 `check_events`

**Interfaces:**
- Consumes：Task 9 写的 `heiress_neighbor_gone`、`heiress_neighbor_close`；Task 10 写的 `heiress_diy_open`、`heiress_diy_h1`、`heiress_diy_c2`、`heiress.finale`。
- Produces（数据）：`events` 块追加 8 个，共 46 个。

- [ ] **Step 1: 写失败的检查**：在 `test_events.py` 里加 `NEIGHBOR`、`EXPECT2`、`PART2`；`check_events` 末尾的键集合断言从 `!= PART1` 改成 `!= PART1 | PART2`，失败信息里的两处差集同步改；`want_tough` 里加一项 `"heiress_diy": 2`；照遍历 `EXPECT1` 的那个循环，再写一个遍历 `EXPECT2` 的循环；最后把下面第二段代码追加到 `check_events` 末尾

```python
NEIGHBOR = {"items": [{"item": CH, "count": 1}], "tagsAll": ["heiress_neighbor_close"], "tagsNone": ["heiress_neighbor_gone"]}
EXPECT2 = {
    "heiress_diy": ((33, 33, None, None), {"attributes": {"morale": 10}, "counter": {"key": "tough", "add": 2},
                                          "addTags": ["heiress_diy_done"]}),
    "heiress_neighbor_gift": (None, {"giveItems": [2115] * 2 + [2123] * 3, "attributes": {"morale": 10}}),
    "heiress_windowsill_kept": ((49, None, None, None), {"attributes": {"morale": 10}, "addTags": ["heiress_story_done"]}),
    "heiress_windowsill_sold": ((49, None, None, None), {"attributes": {"morale": 10}, "addTags": ["heiress_story_done"]}),
}
PART2 = set(EXPECT2) | {"heiress_last_bottle", "heiress_finale_alone", "heiress_finale_shared", "heiress_finale_keep"}
```

把下面这段追加到 `check_events` 末尾：

```python
    sandbags = by_key.get("heiress_neighbor_sandbags", {}).get("trigger", {}).get("conditions", {})
    if "heiress_neighbor_gone" not in sandbags.get("tagsNone", []):
        fail("对门的人 没有按对门的人是否还在分流")
    diy = by_key.get("heiress_diy", {})
    task = diy.get("task", {})
    if task.get("hours") != 240 or task.get("conditions") != {"tagsAll": ["heiress_diy_h1", "heiress_diy_c2"]}:
        fail(f"靠自己 的任务不对：{task}")
    if task.get("failRewards") != {"attributes": {"morale": -5}, "counter": {"key": "escape", "add": 1},
                                   "addTags": ["heiress_diy_failed"], "removeTags": ["heiress_diy_open", "heiress_diy_h1"]}:
        fail("靠自己 超时的奖励不对")
    for key, day, cond in (
        ("heiress_neighbor_gift", 34, {"tagsAll": ["heiress", "heiress_diy_done", "heiress_share_on"],
                                      "tagsNone": ["heiress_neighbor_gone"]}),
        ("heiress_windowsill_kept", 49, {"tagsAll": ["heiress", "heiress_finale_done"],
                                        "tagsNone": ["heiress_pearls_sold", "heiress_pearls_traded"]}),
        ("heiress_windowsill_sold", 49, {"tagsAll": ["heiress", "heiress_finale_done"],
                                        "tagsAny": ["heiress_pearls_sold", "heiress_pearls_traded"]}),
    ):
        trig = by_key.get(key, {}).get("trigger", {})
        if (trig.get("dayMin"), trig.get("dayMax"), trig.get("conditions"), trig.get("recheck")) != (day, None, cond, True):
            fail(f"{key} 的触发条件不对：{trig}")
    for key, art in (("heiress_diy", 10206), ("heiress_neighbor_gift", 40531)):
        if by_key.get(key, {}).get("illustrationOf") != art:
            fail(f"{key} 借的插图不对")
    bottle = by_key.get("heiress_last_bottle", {})
    if (bottle.get("trigger", {}).get("dayMin"), bottle.get("trigger", {}).get("dayMax")) != (46, None):
        fail("留到最后的那瓶不是第 46 天")
    bottle_requires = [option.get("requires") for option in bottle.get("options", [])]
    if bottle_requires != [NEED_CHAMPAGNE, NEIGHBOR, None]:
        fail(f"终章的选项条件是 {bottle_requires}")
    for key in ("heiress_finale_alone", "heiress_finale_shared", "heiress_finale_keep"):
        if by_key.get(key, {}).get("rewards", {}).get("script") != "heiress.finale":
            fail(f"{key} 没有指向 heiress.finale")
    for key in ("heiress_finale_alone", "heiress_finale_shared"):
        if by_key.get(key, {}).get("rewards", {}).get("takeItems") != [CH]:
            fail(f"{key} 没有扣香槟")
    if "takeItems" in by_key.get("heiress_finale_keep", {}).get("rewards", {}):
        fail("不开了 不该扣香槟")
```

`OPTION_TEXTS` 里加一行：`"heiress_last_bottle": ["一个人喝", "和对门的人喝", "不开了"]`。

- [ ] **Step 2: 跑一遍确认失败**

Run: 事件检查
Expected: `EVENTS_FAIL 事件的键不对：…少了 […]

- [ ] **Step 3: 追加第四、五幕的 8 个事件**

照 spec 的两张表和上面的断言写。`heiress_diy` 是任务型：`hours` 240，完成条件是同时有 `heiress_diy_h1` 和 `heiress_diy_c2`，`info` 写「收获 1 次自己种的东西，亲手制作 2 次」。三个终章结果事件的 `rewards` 都写 `"script": "heiress.finale"`。`heiress_neighbor_gift`、两个尾声事件都写 `"recheck": true`。`heiress_diy` 借插图 10206，`heiress_neighbor_gift` 借 40531。

- [ ] **Step 4: 跑到通过**

Run: 事件检查 → `EVENTS_OK`；数据检查 → `DATA_OK`；Lua 测试 → `8 passed, 0 failed`；离线 schema → `SCHEMA_OK 7`

- [ ] **Step 5: 提交检查点**（按全局约束，用户要求时才提交）

---

### Task 14: 灾前对话

**Files:**
- Create: `mods/collegegirl_look_cards/data/heiress_dialogues.json`
- Create: `tests/collegegirl_look_cards/test_dialogues.py`
- Test: `test_dialogues.py` 的 `check_dialogues`

**Interfaces:**
- Consumes：`heiress` 标签（Task 8 打）。复用 `test_data.py` 的 `MOD`、`load`、`blocks`（`from test_data import …`）。
- Produces（数据）：`dialogues` 块 2 组，各只能领一次。
- Produces（检查）：`test_dialogues.py` 自己有 `main()`（调 `check_dialogues(problems.append, blocks().get("dialogues", []))`，出错打印 `DIALOGUES_FAIL <原因>`、退出码 1；通过打印 `DIALOGUES_OK`、退出码 0）和脚本入口（写法同 `test_data.py` 末尾）。

- [ ] **Step 1: 写失败的检查**：新建 `test_dialogues.py`，顶部是 `import sys`、`from test_data import MOD, load, blocks`，然后是下面的常量和函数，末尾是 Interfaces 说的 `main()` 和脚本入口

```python
DIALOGUES = {
    "heiress_hardware": (32, "heiress_hw_done", "全要了", [20310] * 8 + [20300] * 6 + [20301] * 6),
    "heiress_market": (25, "heiress_mk_done", "这些全包起来", [2111] * 3 + [2119] * 4 + [2539] + [2118] * 2),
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
            text = line.get("text", {}).get("zh", "")
            if line.get("who") not in ("npc", "me") or not 0 < len(text) <= 120 or not line.get("text", {}).get("en"):
                fail(f"{key} 有一句台词不合法：{text[:20]}")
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
            if not option["text"].get("en"):
                fail(f"{key} 的选项缺英文")
```

- [ ] **Step 2: 跑一遍确认失败**

Run: 对话检查
Expected: `DIALOGUES_FAIL 对话的键不对：[]`

- [ ] **Step 3: 写 `data/heiress_dialogues.json`**

两组，都是起始一段、不嵌套：条件是 `tagsAll: ["heiress"]` 加 `tagsNone: [<领过的标签>]`；`lines` 写 4 到 8 句中英文，`who` 是 `npc` 或 `me`；两个选项，领东西的那个带 `rewards` 和 `"end": true`，「再看看」只有 `"end": true`。内容照 spec 的「灾前对话」表。

- [ ] **Step 4: 跑到通过**

Run: 对话检查 → `DIALOGUES_OK`；数据检查 → `DATA_OK`；离线 schema → `SCHEMA_OK 7`

- [ ] **Step 5: 提交检查点**（按全局约束，用户要求时才提交）

---

### Task 15: 专属物品图标

这一步要用户先用即梦出三张图，出好之前不做。

**Files:**
- Modify: `mods/collegegirl_look_cards/data/heiress_items.json`
- Create（用户出图）：`mods/collegegirl_look_cards/icons/champagne.png`、`icons/pearls.png`、`icons/black_card.png`
- Modify: `tests/collegegirl_look_cards/test_data.py`
- Test: `test_data.py` 的 `check_icons`

**Interfaces:**
- Produces：三件物品各多一个 `icon` 字段。

- [ ] **Step 1: 写失败的检查**：加下面的函数，`main()` 里调用 `check_icons(problems.append, data.get("items", []))`

```python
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
```

同时把 Task 4 的 `check_items` 里「现在不该写 icon」那两行删掉。

- [ ] **Step 2: 等用户放图**

三张图放进 `mods/collegegirl_look_cards/icons/`，PNG，长宽都不超过 1024 像素，单张不超过 512 KB，建议 256 像素、透明底。

- [ ] **Step 3: 加 `icon` 字段，跑到通过**

Run: 数据检查 → `DATA_OK`；离线 schema → `SCHEMA_OK 7`

- [ ] **Step 4: 提交检查点**（按全局约束，用户要求时才提交）

---

### Task 16: 官方校验、部署、实测清单

**Files:**
- Create: `docs/champagne_heiress/manual-checks.md`
- Modify（部署）：`E:\SteamLibrary\steamapps\common\Survival Log\Mods\collegegirl_look_cards\`（整个目录覆盖）

**Interfaces:**
- Consumes：前 14 个任务的全部产物。
- Produces：一份过得了官方校验的 Mod，和一份进游戏实测清单。

- [ ] **Step 1: 全部自动检查跑一遍**

Run: Lua 测试 → `8 passed, 0 failed`；数据检查 → `DATA_OK`；事件检查 → `EVENTS_OK`；对话检查 → `DIALOGUES_OK`；离线 schema → `SCHEMA_OK 7`

- [ ] **Step 2: 确认游戏已关，再跑官方校验**

`Get-Process -Name SurvivalLog` 没有输出才能继续。游戏开着时 `validate.ps1` 退出码是 5，关游戏不是执行者能做的事，关不了就记为延后。

Run: 官方校验
Expected: `VALIDATE_EXIT=0`

再到 `E:\SteamLibrary\steamapps\common\Survival Log\Mods\mod_report.txt` 里找 `collegegirl_look_cards`，逐项核对：

- `Status: loaded`，下面没有 `Problems`。
- `Character select (1 card, 0 card edits)` 那一行里是 `"evening_dress"`、`story of neighborgirl`、`own portrait`、`own model`。
- `Scripts:` 那一行是 `not loaded (scripts are checked but not run in validation mode) - 9 file(s), api 7`（校验模式不运行脚本，这是正常的），下面的脚本语法检查是 0 个错误。真正进游戏后启动报告里才是 `Scripts: loaded`。
- 条目数：items 3、buffs 7、events 46、contacts 2、messages 11、dialogues 2。

- [ ] **Step 3: 部署到游戏目录**

```powershell
Copy-Item -Recurse -Force 'E:\Game\Mod\survivallog-workshop-mods\mods\collegegirl_look_cards' 'E:\SteamLibrary\steamapps\common\Survival Log\Mods\'
```

拷完用 `diff -rq` 核对仓库份和游戏目录里那份逐字节一致。同样要游戏关着；关不了就跳过，把命令写进实测清单让用户执行。

- [ ] **Step 4: 写实测清单**

照 `docs/challenge_pact/manual-checks.md` 的结构写 `docs/champagne_heiress/manual-checks.md`：

- 「准备」：部署和校验的两条命令；改数据要重启、只改脚本开着开发者模式读一次档就生效；在 Mod 管理里打开开发者模式；用专门的测试存档；第一次启用要在 Mod 管理页确认含脚本的 Mod。
- 「日志在哪」：`%USERPROFILE%\AppData\LocalLow\LLS\SLGame\Player.log`，本 Mod 的行以 `[heiress]` 开头；诊断开关在 `scripts\heiress\diag.lua`。
- 「A. 未确认项的探针」：spec「补充说明」的 10 条，每条写做什么、看什么。
- 「B. 功能验收」：spec「要覆盖的部分」逐条变成勾选项，事件按五幕的顺序列全 19 个节点，四个包裹的两个版本各验一次。

- [ ] **Step 5: 提交检查点**（按全局约束，用户要求时才提交）
