# 幸运老虎机 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**目标：** 做一个官方格式的 Mod：灾前的特价超市里摆一台脚本生成的老虎机，摇一次 $50，先抽结果再演滚轮，三个图案相同中奖、两个相同退回 $50，新开局第一次免费。

**做法：** 家具和窗口是数据文件，机台模型和图标由脚本生成。一次摇奖的结算在点击那一下做完（`slots.spin`），滚轮动画用窗口定时器演（`slots.reels`），结果从一张万分比的结果表里抽（`slots.table`）。测试沿用挑战契约的沙盒，在本 Mod 的 `env.lua` 里补上改钱、定时器和特效的桩。

**技术栈：** 官方格式 Mod（`format` 23、`api` 10）、Lua 5.2、JSON、GLB 2.0；测试用 `uv run --no-project --with lupa`（Lua 5.2 沙盒）、`jsonschema`（离线 schema）、`matplotlib`（模型预览图）。

**依据：** `docs/lucky_slots/lucky-slots-spec.md`（决策记录 `docs/lucky_slots/lucky-slots-adr.md`）。执行者三份都要读。

## 全局约束

- Mod 在 `mods/lucky_slots/`，这个文件夹整个会上传工坊，里面只放 Mod 文件：`mod.json`、`data/`、`scripts/`、`models/`、`icons/`。
- 身份固定：`format: 23`；`api: 10`；`id: com.local.survivallog.lucky_slots`（发布后不可改）；`version: "1.0.0"`；`name` zh「幸运老虎机」、en `Lucky Slots`；`author: "Night"`；`tags: ["Balance", "Decoration"]`。不写 `permissions`、`workshopItem`、`$schema`。
- key 固定：家具 `slot_machine`；窗口 `slot_machine`、`slot_paytable`；存储键 `slots_free`；模块 `slot_machine`、`slots.table`、`slots.spin`、`slots.reels`。
- 结果表固定（万分比）：成本 `50`；六个图案按贵到贱是物品 `2915, 2539, 2551, 2125, 2127, 2533`（XO、西瓜、葡萄、香蕉、红富士苹果、草莓），三个一样的权重 `20, 30, 60, 140, 240, 450`，奖金 `5000, 2000, 800, 300, 150, 100`；两个相同权重 `3000`、退回 `50`；未中 `6060`。平均回报 `48.1`，必须小于 `50`。
- 窗口路径固定：`reel1` `reel2` `reel3` `msg` `prize` `free` `ready`。`msg` 取值：`0` 未摇、`1` 没中、`2` 两个相同、`3` 三个相同、`4` 大奖、`5` 钱不够、`6` 这一次免费、`7` 奖金发不出。
- 动画固定：间隔 `80` 毫秒，三个滚轮在第 `12, 15, 18` 帧停住，定时器标签 `spin`。
- 文案里的金额符号用 `$`，和游戏界面一致。中英文都要写。
- Lua 5.2：没有 `//`、位运算、`io`、`os`、`load`。每个 Lua 模块不超过 500 行，`tools/` 和 `tests/` 下的每个 Python 文件不超过 300 行。不写注释。
- 所有文件 UTF-8 无 BOM。
- 一次事件调用的官方上限，沙盒会查，超了报错：改钱合计 4 次、单次 1–100000；`ui.after` 8 次、同时挂着 16 个、间隔 16–10000 毫秒。
- 结算只发生在玩家点击那一下。定时器到点的调用里不碰钱。
- 测试沙盒直接用 `tests/challenge_pact/sandbox.lua`，不复制、不挪动、不改它。本计划只往 `tests/lucky_slots/` 加文件。
- 不出图：没有 `textures/`，不动 `docs/lucky_slots/prompts/` 和 `dreamina-state.json`。
- 写文件前先读 `karpathy-guidelines` skill 全文。
- 提交检查点：用户规则是只在明确要求时提交，各任务的提交步骤一律跳过，除非用户当场要求。不建分支，不建 worktree。
- 游戏单实例红线：`SurvivalLog.exe` 在运行时不启动游戏、不等待、不结束进程，停下报告。`steam_appid.txt` 只在校验期间存在。

命令简写：

- Lua 测试：`uv run --no-project --with lupa python tests/lucky_slots/run.py`
- 数据检查：`uv run --no-project python tests/lucky_slots/test_data.py`
- 模型检查：`uv run --no-project python tests/lucky_slots/test_model.py`
- 离线 schema：`uv run --no-project --with jsonschema python tests/lucky_slots/check_schema.py`
- 生成模型：`uv run --no-project python tools/slots_gen_model.py`
- 生成图标：`uv run --no-project python tools/slots_gen_icon.py`
- 模型预览图：`uv run --no-project --with matplotlib --with numpy python tools/slots_preview.py`
- 官方校验：`powershell -NoProfile -ExecutionPolicy Bypass -File 'tools\validate.ps1' -ModFolder lucky_slots`

## 文件结构

```
mods/lucky_slots/
  mod.json                      新：身份和简介
  data/slots_windows.json       新：老虎机窗口、奖励一览窗口
  data/slots_furniture.json     新：机台家具
  models/slot_machine.glb       新：脚本生成的机台
  icons/slot_machine.png        新：脚本生成的家具图标
  scripts/main.lua              新：订阅 game_start
  scripts/slot_machine.lua      新：窗口模块，收打开、点击、定时器
  scripts/slots/table.lua       新：结果表、抽签、演出图案
  scripts/slots/spin.lua        新：一次摇奖的结算
  scripts/slots/reels.lua       新：滚轮动画、特效、音效
tools/
  slots_gen_model.py            新：生成 GLB
  slots_gen_icon.py             新：生成图标 PNG
  slots_preview.py              新：把 GLB 画成预览图
tests/lucky_slots/
  run.py、env.lua               新：运行器和环境扩展
  test_*.lua                    新：沙盒里的脚本逻辑测试
  test_data.py、test_model.py、check_schema.py   新：数据和模型检查
docs/lucky_slots/
  superpowers/plans/2026-12-22-lucky-slots.md     本计划
  prototype/slot_machine_preview.png              新：模型预览图
  manual-checks.md                               新：进游戏实测清单
```

## 审查重点

spec 暗含、但最容易伤到玩家的五种情况。每一条都有任务用测试钉住：

1. **灾后，或没有灾前阶段的档，从入口页打开**：按钮必须置灰，点了什么都不发生。→ Task 5 Step 1（`closed`）、Task 7 Step 1。
2. **现金正好 $49 和 $50**：$50 能摇、摇完余额对；$49 一分不扣、不抽结果。→ Task 5 Step 1。
3. **滚动中关窗再打开**：滚动标志必须清掉，否则按钮永远是灰的。→ Task 7 Step 1。
4. **奖金发不出（每日额度用完）**：扣掉的钱不退、不重复扣，提示第 7 种，脚本不报错。→ Task 5 Step 1、Task 6 Step 1。
5. **模型面朝里**：游戏里鼠标悬停没有描边。→ Task 3 Step 1 的绕向检查。

---

### Task 1: 测试运行器与环境扩展

**Files:**
- Create: `tests/lucky_slots/run.py`
- Create: `tests/lucky_slots/env.lua`
- Test: `tests/lucky_slots/test_env.lua`

**Interfaces:**
- Consumes：`tests/challenge_pact/sandbox.lua` 提供的 `reset()`、`reload_main()`、`fire(name, e)`、`stub`、`called(name)`、`eq`、`deep`、`stub.random`（`math.random` 的取值队列）、`stub.ui_set`（每次 `ui.set` 的 `{ 窗口, 路径, 值 }`）。
- Produces（后面的测试都用）：
  - `run.py`：同 `tests/collegegirl_look_cards/run.py`，只改四个路径。`MOD_SCRIPTS` 指向 `mods/lucky_slots/scripts`，`DATA_DIR` 指向它的 `data`，`SANDBOX` 指向 `tests/challenge_pact/sandbox.lua`，`ENV` 指向 `tests/lucky_slots/env.lua`。`fixture_scripts` 仍指向挑战契约的 `fixtures`。
  - `stub.money`（默认 `0`）、`stub.given`（今天已给，默认 `0`）。`reset()` 把两者清零并清空挂着的定时器。`player.money()` 返回 `stub.money`。
  - 三种调用情境，由 env 计一次调用的次数，都返回 `fn` 的全部返回值：`act(fn, ...)` 是玩家操作，改钱和 `ui.after` 可用；`timed(fn, ...)` 是定时器到点，改钱返回 `nil, "blocked"`，`ui.after` 可用（官方规定到点的那一次可以接着挂）；`fire(name, e)` 是世界事件，改钱和挂定时器都返回 `nil, "blocked"`。
  - `money.pay(n)`、`money.give(n)`：`n` 不是 1–100000 的整数报错 `money: bad amount`；一次调用合计超过 4 次报错 `money limit 4`。先判情境：不在 `act` 里一律返回 `nil, "blocked"`，不看余额。`pay` 钱不够返回 `nil, "not_enough"`、余额不变。`give` 会让 `stub.given` 超过 200000 时返回 `nil, "blocked"`、一分不给。玩家操作里金额合法的每次调用都记进调用记录 `money.pay`、`money.give`（钱不够、被额度挡住的也记），第一项参数是金额。`money.give_left()` 返回 `200000 - stub.given`。
  - `ui.after(win, ms, tag)`：`ms` 不是 16–10000 的整数报错 `ui.after: bad ms`；一次调用超过 8 次报错 `ui.after limit 8`；挂着的满 16 个返回 `nil, "blocked"`。挂上的按先后排队，记 `ui.after`。
  - `ui.play(win, preset, options)` 记 `ui.play`、返回 `true`。`sound.play(key)` 记 `sound.play`、返回 `true`。`ui.fx` 沙盒已记。
  - `tick()`：取出最早挂上的定时器，在 `timed` 情境里调 `on_ui_hook({ win = <窗口>, node = <标签>, timer = true })`；没有挂着的返回 `false`。`pending_count()` 返回挂着的个数。`run_timers()` 一直 `tick()` 到没有为止，返回触发次数；触发超过 1000 次报错 `run_timers: too many ticks`，报错前先清空队列。
  - `click(node)`：在 `act` 情境里调 `on_ui_hook({ win = "slot_machine", node = node })`。`open_window()`：先清空挂着的定时器（游戏关窗时就这样），再在 `act` 情境里调 `on_ui_hook({ win = "slot_machine", open = true })`。
  - `on_ui_hook`：默认 `function(e) return require("slot_machine").on_ui(e) end`，调用时才 `require`。测试可以换掉，`reset()` 不动它。
  - `last_set(win, path)`：返回最近一次 `ui.set(win, path, …)` 写进去的值，没写过返回 `nil`。

- [ ] **Step 1: 写失败的测试** `tests/lucky_slots/test_env.lua`

```lua
local hook, hits = on_ui_hook, {}
reset(); eq(stub.money, 0, "默认没钱"); eq(stub.given, 0, "今天还没给过"); eq(player.money(), 0)

eq(select(2, money.pay(50)), "blocked", "事件外不能扣钱")
eq(pcall(money.pay, 0), false, "金额必须是正整数")
eq(pcall(money.give, 1.5), false, "金额必须是整数")

stub.money = 100
act(function() eq(money.pay(50), true, "点击里能扣钱") end)
eq(stub.money, 50, "扣了 50"); eq(called("money.pay")[1][1], 50)
act(function() eq(select(2, money.pay(51)), "not_enough", "钱不够") end); eq(stub.money, 50, "不够时一分不扣")
eq(called("money.pay")[2][1], 51, "钱不够的那次也记")

stub.money = 1000
eq(pcall(act, function() for _ = 1, 3 do money.pay(1); money.give(1) end end), false, "一次调用合计超过 4 次报错")
eq(select(2, money.pay(1)), "blocked", "出错后情境已清掉")
act(function() eq(money.pay(1), true, "换一次调用重新计数") end)

stub.given = 199000
act(function()
  eq(select(2, money.give(5000)), "blocked", "超过每日额度一分不给")
  eq(money.give(1000), true); eq(money.give_left(), 0, "额度用完")
end)
eq(called("money.give")[#called("money.give") - 1][1], 5000, "被额度挡住的那次也记")

eq(select(2, ui.after("slot_machine", 80, "spin")), "blocked", "事件外不能挂定时器")
eq(pcall(ui.after, "slot_machine", 15, "spin"), false, "间隔太短报错")
act(function() for _ = 1, 8 do eq(ui.after("slot_machine", 80, "spin"), true) end end)
eq(pending_count(), 8, "挂上了 8 个")
eq(pcall(act, function() for _ = 1, 9 do ui.after("slot_machine", 80, "spin") end end), false, "一次调用最多挂 8 个")
act(function() eq(select(2, ui.after("slot_machine", 80, "spin")), "blocked", "挂满 16 个") end)

on_ui_hook = function(e)
  hits[#hits + 1] = e.open and "open" or e.node
  if e.node == "a" then ui.after("slot_machine", 80, "a2") end
  money.pay(1)
end
local hook2 = on_ui_hook
reset(); eq(on_ui_hook == hook2, true, "reset 不动钩子"); stub.money = 100
act(function() ui.after("slot_machine", 80, "a"); ui.after("slot_machine", 80, "b") end)
eq(tick(), true, "触发一个"); eq(hits[1], "a", "先挂的先触发"); eq(stub.money, 100, "定时器里不能扣钱")
eq(pending_count(), 2, "定时器里可以接着挂")
eq(run_timers(), 2, "剩下的两个"); eq(tick(), false, "没有挂着的了")
act(function() ui.after("slot_machine", 80, "c") end)
open_window()
eq(pending_count(), 0, "关窗清掉定时器"); eq(hits[#hits], "open", "关窗后再打开")
click("spin"); eq(hits[#hits], "spin", "点击情境带着节点调钩子")

event.on("game_start", function()
  eq(select(2, money.pay(1)), "blocked", "世界事件里不能扣钱")
  eq(select(2, ui.after("slot_machine", 80, "x")), "blocked", "世界事件里不能挂定时器")
end)
fire("game_start", {}); eq(pending_count(), 0, "世界事件里挂不上定时器")

on_ui_hook = function(e) ui.after("slot_machine", 80, "loop") end
act(function() ui.after("slot_machine", 80, "loop") end)
local ok, err = pcall(run_timers)
eq(ok, false, "永远不停的定时器会被保险丝拦下")
eq(tostring(err):find("run_timers: too many ticks", 1, true) ~= nil, true, "报的是保险丝")
eq(pending_count(), 0, "保险丝断开后队列清空")
on_ui_hook = hook
eq(last_set("slot_machine", "msg"), nil, "没写过的路径返回 nil")

act(function() ui.play("slot_machine", "rays", { color = "gold" }); sound.play("official:coin") end)
eq(called("ui.play")[1][2], "rays"); eq(called("sound.play")[1][1], "official:coin")
```

- [ ] **Step 2: 写 `run.py`，跑一遍确认失败**

`run.py` 照 Interfaces 写。

Run: Lua 测试
Expected: `FAIL test_env.lua`，原因是找不到 `env.lua`。

- [ ] **Step 3: 写 `env.lua`**

按 Interfaces 写。先存沙盒的 `reset`、`fire`，再定义自己的。计数器在 `act`、`timed`、`fire` 开始时清零。定时器队列里每项存窗口、标签。

- [ ] **Step 4: 跑到通过**

Run: Lua 测试
Expected: `PASS test_env.lua` 和 `1 passed, 0 failed`

- [ ] **Step 5: 提交检查点**（按全局约束，用户要求时才提交）

---

### Task 2: mod.json 与两个数据文件

**Files:**
- Create: `mods/lucky_slots/mod.json`
- Create: `mods/lucky_slots/data/slots_windows.json`
- Create: `mods/lucky_slots/data/slots_furniture.json`
- Test: `tests/lucky_slots/test_data.py`、`tests/lucky_slots/check_schema.py`

**Interfaces:**
- Produces（后面的任务都依赖）：
  - 窗口 `slot_machine` 的脚本路径就是全局约束里的八个。三个滚轮是三个 `list`，各一行，行模板是绑到 `row.item` 的物品格。
  - `slot_paytable` 没有脚本，六行的物品顺序和奖金与结果表一致。
  - 家具一件：落地小件、`place` 是 `discount_mart`、`openWindow` 是 `slot_machine`、带灯、价格 `120`。
  - `test_data.py` 里的常量 `SYMBOLS`、`PAYS`、`WIN_PATHS`、`FURNITURE`，后面改数据时同步改这里。

- [ ] **Step 1: 写失败的检查** `tests/lucky_slots/test_data.py`

顶部是 `import json`、`import sys`、`from pathlib import Path`，然后是常量和下面的函数。`main()` 把问题收进 `problems`，有问题逐行打印并以 `DATA_FAIL <条数>` 退出 1，否则打印 `DATA_OK`。

```python
MOD = ROOT / "mods" / "lucky_slots"
OFFICIAL = Path(r"E:\SteamLibrary\steamapps\common\Survival Log\Mods\_Guide\data\OfficialItems.json")
SYMBOLS = [2915, 2539, 2551, 2125, 2127, 2533]
PAYS = [5000, 2000, 800, 300, 150, 100]
WIN_PATHS = {"reel1", "reel2", "reel3", "msg", "prize", "free", "ready"}
FURNITURE = {
    "key": "slot_machine", "slot": "small",
    "name": {"zh": "幸运老虎机", "en": "Lucky Slot Machine"},
    "desc": {"zh": "灾前摆在特价超市里。摇一次 $50，三个图案相同中奖。",
             "en": "Stands in the pre-disaster discount mart. A spin costs $50; three of a kind wins."},
    "icon": "icons/slot_machine.png", "model": "models/slot_machine.glb", "price": 120,
    "light": {"preset": "floor_lamp"}, "place": "discount_mart", "openWindow": "slot_machine",
}
```

`check_mod`：`mod.json` 的键集合是 `api author description format id name tags version`；各字段等于全局约束里的值；简介两种语言都在 1000 字以内，中文含「扣主角的钱」「给主角钱」「玩家自制」「v1.2.24806」，英文含 `takes money`、`gives money`、`Fan-made`、`v1.2.24806`。

`check_windows(windows)`：按 key 取出 `main`、`paytable`。
- `main`：`gameEntry` 是 `True`，没有 `hotkey`，`script` 是 `"slot_machine"`，`size` 是 `"m"`，`ambience` 是 `{"preset": "glow", "color": "gold"}`。
- 递归收集 `main["root"]` 里的全部节点。`bind == "win"` 的节点的 `name` 集合等于 `WIN_PATHS`。
- 对 `i` 在 `1..3`：有一个 `list` 节点，`id` 和 `name` 都是 `f"reel{i}"`，`bind == "win"`，`maxRows == 1`，`template == [{"type": "itemSlot", "itemBind": {"bind": "row", "name": "item"}}]`。
- 对 `v` 在 `1..7`：有一个 `text` 节点的 `visibleIf == {"bind": "win", "name": "msg", "op": "eq", "value": v}`。`v` 是 `3`、`4` 的那两个 `args == [{"bind": "win", "name": "prize"}]`。
- 按钮 `spin_free`：`visibleIf == {"bind": "win", "name": "free", "op": "has"}`，`enabledIf == {"bind": "win", "name": "ready", "op": "has"}`，`action == {"do": "script"}`。按钮 `spin` 只有 `visibleIf` 的 `op` 不同，是 `"not"`。按钮 `paytable` 的 `action == {"do": "openWindow", "window": "slot_paytable"}`。
- 有一个 `text` 节点的 `args == [{"bind": "money"}]`，有一个的 `visibleIf == {"bind": "phase", "op": "eq", "value": 1}`。
- `paytable`：`menuEntry` 是 `True`，没有 `script`、`gameEntry`。根里 `itemSlot` 节点的 `item` 依次是 `SYMBOLS`；和它们同在一行的 `text` 去掉千位逗号后含 `str(PAYS[i])`。
- 两个窗口里没有 `canvas`、`image`；每个 `text` 字段都是带非空 `zh`、`en` 的字典。

`check_furniture(furniture)`：只有一件，等于 `FURNITURE`。

`check_files`：`mods/lucky_slots` 下每个文件都不是 BOM 开头；`data/*.json` 顶层都没有 `texts`；`scripts/` 下已有的 `.lua` 文件名只用小写字母、数字、下划线，每个不超过 500 行。

`check_schema.py` 照 `tests/collegegirl_look_cards/check_schema.py` 写，只把 `MOD` 指向 `mods/lucky_slots`。

- [ ] **Step 2: 跑一遍确认失败**

Run: 数据检查
Expected: `DATA_FAIL`，第一条是 `mod.json` 不存在。

- [ ] **Step 3: 写三个文件**

`mod.json`：

```json
{
  "format": 23,
  "api": 10,
  "id": "com.local.survivallog.lucky_slots",
  "version": "1.0.0",
  "name": { "zh": "幸运老虎机", "en": "Lucky Slots" },
  "author": "Night",
  "description": {
    "zh": "灾前的特价超市里多了一台幸运老虎机，走过去点一下就能玩。\n每次 $50，三个滚轮停在水果和 XO 的图案上：三个一样中奖（最高 $5,000），两个相同退回 $50。新开局的第一次免费。\n只在灾前营业，灾变时机器随超市家具一起消失。平均回报约 96%，刷不出钱。\n需要游戏 v1.2.24806 或更新版本。\n含脚本：会扣主角的钱、给主角钱。玩家自制，与游戏官方无关。",
    "en": "A lucky slot machine stands in the pre-disaster discount mart. Walk up and click to play.\nEach spin costs $50. Three reels stop on fruit and XO symbols: three of a kind wins (up to $5,000), a pair returns your $50. The first spin of a new run is free.\nPre-disaster only. The machine disappears with the shop furniture when the disaster hits. Average return is about 96%, so it can't print money.\nNeeds game v1.2.24806 or newer.\nContains scripts: it takes money from the protagonist and gives money back. Fan-made, not affiliated with the game's developers."
  },
  "tags": ["Balance", "Decoration"]
}
```

`data/slots_windows.json`（两个滚轮的 `template` 相同，省略号处照第一个写）：

```json
{
  "windows": [
    { "key": "slot_machine", "title": { "zh": "幸运老虎机", "en": "Lucky Slots" }, "size": "m",
      "gameEntry": true, "script": "slot_machine", "ambience": { "preset": "glow", "color": "gold" },
      "root": { "type": "column", "children": [
        { "type": "row", "gap": "s", "align": "center", "children": [
          { "type": "list", "id": "reel1", "bind": "win", "name": "reel1", "maxRows": 1,
            "template": [ { "type": "itemSlot", "itemBind": { "bind": "row", "name": "item" } } ] },
          { "type": "list", "id": "reel2", "bind": "win", "name": "reel2", "maxRows": 1, "template": [ … ] },
          { "type": "list", "id": "reel3", "bind": "win", "name": "reel3", "maxRows": 1, "template": [ … ] } ] },
        { "type": "text", "style": "caption",
          "text": { "zh": "三个图案相同中奖，两个相同退回 $50。", "en": "Three of a kind wins. A pair returns your $50." } },
        { "type": "text", "tone": "muted", "text": { "zh": "没中，再来一次。", "en": "No win. Try again." },
          "visibleIf": { "bind": "win", "name": "msg", "op": "eq", "value": 1 } },
        { "type": "text", "text": { "zh": "两个相同，退回 $50。", "en": "A pair. Your $50 is back." },
          "visibleIf": { "bind": "win", "name": "msg", "op": "eq", "value": 2 } },
        { "type": "text", "tone": "good", "text": { "zh": "三个相同！奖金 ${0}", "en": "Three of a kind! You win ${0}" },
          "args": [ { "bind": "win", "name": "prize" } ], "visibleIf": { "bind": "win", "name": "msg", "op": "eq", "value": 3 } },
        { "type": "text", "tone": "good", "style": "title", "text": { "zh": "大奖！三个 XO，奖金 ${0}", "en": "JACKPOT! Three XO. You win ${0}" },
          "args": [ { "bind": "win", "name": "prize" } ], "visibleIf": { "bind": "win", "name": "msg", "op": "eq", "value": 4 } },
        { "type": "text", "tone": "bad", "text": { "zh": "钱不够，摇一次要 $50。", "en": "Not enough cash. A spin costs $50." },
          "visibleIf": { "bind": "win", "name": "msg", "op": "eq", "value": 5 } },
        { "type": "text", "tone": "good", "text": { "zh": "这一次免费，不扣钱。", "en": "This one is on the house." },
          "visibleIf": { "bind": "win", "name": "msg", "op": "eq", "value": 6 } },
        { "type": "text", "tone": "bad", "text": { "zh": "今天的奖金额度用完了，这一单发不出。", "en": "Today's prize allowance is used up. This prize can't be paid." },
          "visibleIf": { "bind": "win", "name": "msg", "op": "eq", "value": 7 } },
        { "type": "text", "tone": "bad", "text": { "zh": "灾难之后机器已经停用。", "en": "The machine is shut down after the disaster." },
          "visibleIf": { "bind": "phase", "op": "eq", "value": 1 } },
        { "type": "text", "text": { "zh": "现金 ${0}", "en": "Cash ${0}" }, "args": [ { "bind": "money" } ] },
        { "type": "row", "gap": "s", "children": [
          { "type": "button", "id": "spin_free", "text": { "zh": "免费摇一次", "en": "Free spin" }, "action": { "do": "script" },
            "visibleIf": { "bind": "win", "name": "free", "op": "has" }, "enabledIf": { "bind": "win", "name": "ready", "op": "has" } },
          { "type": "button", "id": "spin", "text": { "zh": "摇一次 $50", "en": "Spin for $50" }, "action": { "do": "script" },
            "visibleIf": { "bind": "win", "name": "free", "op": "not" }, "enabledIf": { "bind": "win", "name": "ready", "op": "has" } },
          { "type": "button", "id": "paytable", "text": { "zh": "奖励一览", "en": "Prizes" }, "action": { "do": "openWindow", "window": "slot_paytable" } } ] }
      ] } },
    { "key": "slot_paytable", "title": { "zh": "奖励一览", "en": "Prizes" }, "size": "m", "menuEntry": true,
      "root": { "type": "column", "children": [
        { "type": "text", "text": { "zh": "每次 $50。三个图案相同中奖，两个相同退回 $50，其余不中。",
                                    "en": "Each spin costs $50. Three of a kind wins, a pair returns your $50, anything else loses." } },
        { "type": "row", "gap": "s", "align": "center", "children": [
          { "type": "itemSlot", "item": 2915 }, { "type": "text", "text": { "zh": "三个一样：$5,000", "en": "Three of a kind: $5,000" } } ] },
        { "type": "row", "gap": "s", "align": "center", "children": [
          { "type": "itemSlot", "item": 2539 }, { "type": "text", "text": { "zh": "三个一样：$2,000", "en": "Three of a kind: $2,000" } } ] },
        { "type": "row", "gap": "s", "align": "center", "children": [
          { "type": "itemSlot", "item": 2551 }, { "type": "text", "text": { "zh": "三个一样：$800", "en": "Three of a kind: $800" } } ] },
        { "type": "row", "gap": "s", "align": "center", "children": [
          { "type": "itemSlot", "item": 2125 }, { "type": "text", "text": { "zh": "三个一样：$300", "en": "Three of a kind: $300" } } ] },
        { "type": "row", "gap": "s", "align": "center", "children": [
          { "type": "itemSlot", "item": 2127 }, { "type": "text", "text": { "zh": "三个一样：$150", "en": "Three of a kind: $150" } } ] },
        { "type": "row", "gap": "s", "align": "center", "children": [
          { "type": "itemSlot", "item": 2533 }, { "type": "text", "text": { "zh": "三个一样：$100", "en": "Three of a kind: $100" } } ] },
        { "type": "text", "style": "caption",
          "text": { "zh": "新开局的第一次免费。平均回报约 96%。只在灾难之前营业。",
                    "en": "The first spin of a new run is free. Average return is about 96%. Pre-disaster only." } }
      ] } }
  ]
}
```

`data/slots_furniture.json`：

```json
{
  "furniture": [
    { "key": "slot_machine", "slot": "small",
      "name": { "zh": "幸运老虎机", "en": "Lucky Slot Machine" },
      "desc": { "zh": "灾前摆在特价超市里。摇一次 $50，三个图案相同中奖。",
                "en": "Stands in the pre-disaster discount mart. A spin costs $50; three of a kind wins." },
      "icon": "icons/slot_machine.png", "model": "models/slot_machine.glb", "price": 120,
      "light": { "preset": "floor_lamp" }, "place": "discount_mart", "openWindow": "slot_machine" }
  ]
}
```

- [ ] **Step 4: 跑到通过**

Run: 数据检查，然后离线 schema
Expected: `DATA_OK`；`SCHEMA_OK 3`

---

### Task 3: 机台模型与图标

**Files:**
- Create: `tools/slots_gen_model.py`
- Create: `tools/slots_gen_icon.py`
- Create: `tools/slots_preview.py`
- Create: `tests/lucky_slots/test_model.py`
- Generated: `mods/lucky_slots/models/slot_machine.glb`、`mods/lucky_slots/icons/slot_machine.png`、`docs/lucky_slots/prototype/slot_machine_preview.png`

**Interfaces:**
- Produces：
  - `slots_gen_model.py`：无参数，写 GLB，打印 `MODEL_OK <三角面数> <顶点数>`。只标准库。跑两次文件逐字节相同。
  - 模型：单位米，原点在底面中心，+Y 向上，正面朝 +Z。全部顶点落在 x −0.6…0.6、y −0.02…2.0、z −0.6…0.6。一个网格节点，按材质合并成 4 个图元；另有一个空节点 `LightPoint`，位置 `(0, 1.45, 0.1)`。
  - 材质四个：`0` 奶油（基础色 0.95 0.87 0.64，金属度 0，粗糙度 0.6）；`1` 深红（0.52 0.09 0.09，0，0.5）；`2` 深（0.09 0.08 0.07，0.4，0.35）；`3` 灯（1.0 0.82 0.40，0.3，0.3，自发光 0.85 0.62 0.18）。
  - 部件全是轴对齐的长方体，外加一个球（摇杆球，8 段 4 环）：

    | 部件 | x | y | z | 材质 |
    |---|---|---|---|---|
    | 底座 | −0.45…0.45 | 0…0.10 | −0.35…0.35 | 1 |
    | 机身 | −0.42…0.42 | 0.10…1.25 | −0.33…0.33 | 0 |
    | 滚轮面板 | −0.38…0.38 | 0.72…1.20 | 0.33…0.36 | 2 |
    | 滚轮窗 ×3（中心 −0.24、0、0.24，半宽 0.09） | 中心±0.09 | 0.78…1.14 | 0.36…0.375 | 3 |
    | 控制台 | −0.42…0.42 | 0.55…0.72 | 0.33…0.48 | 1 |
    | 出币口 | −0.10…0.10 | 0.30…0.42 | 0.33…0.37 | 3 |
    | 灯箱 | −0.42…0.42 | 1.25…1.58 | −0.30…0.30 | 1 |
    | 灯箱面板 | −0.36…0.36 | 1.30…1.53 | 0.30…0.315 | 3 |
    | 顶盖 | −0.38…0.38 | 1.58…1.66 | −0.26…0.26 | 1 |
    | 摇杆底座 | 0.42…0.47 | 0.70…0.80 | −0.05…0.05 | 2 |
    | 摇杆 | 0.455…0.485 | 0.80…1.05 | −0.015…0.015 | 2 |
    | 摇杆球（球心 0.47 1.08 0，半径 0.06） | | | | 1 |

  - GLB 写法：每个图元的 `POSITION`、`NORMAL`（`VEC3` float）、`TEXCOORD_0`（`VEC2` float，每个面按 0…1 铺）各一个 accessor，索引 `SCALAR` uint16。每个面用 4 个独立顶点，三角形按逆时针绕、法线朝外。JSON 块用空格补齐到 4 字节，BIN 块用 0 补齐。不写 `extensionsRequired`、动画、骨骼、相机。
  - `slots_gen_icon.py`：无参数，写 256×256 的 RGBA PNG，打印 `ICON_OK`。画法：深红底座和顶盖、奶油机身、三个金色滚轮窗、右侧摇杆。
  - `slots_preview.py`：读 GLB，按材质的基础色把三角形画成两张视图（右前方四分之三视角，也就是摇杆这一侧；正右侧），存 1600×900 的 PNG，打印 `PREVIEW_OK <路径>`。
  - `test_model.py`：读 GLB 和图标，有问题逐行打印并以 `MODEL_FAIL <条数>` 退出 1，否则打印 `MODEL_OK`。

- [ ] **Step 1: 写失败的检查** `tests/lucky_slots/test_model.py`

断言：
- 文件头：魔数 `glTF`、版本 `2`、记录的长度等于文件长度。
- `asset.version == "2.0"`；没有 `extensionsRequired`、`skins`、`animations`、`cameras`。
- `len(materials) == 4`；网格只有一个，图元 `4` 个；每个图元 `mode` 是 `4`、属性键集合是 `{"POSITION", "NORMAL", "TEXCOORD_0"}`、索引类型 `5123`。
- 三角形总数不超过 15000，顶点总数不超过 45000，`accessor` 和 `bufferView` 各不超过 1024 个，节点不超过 64 个。
- 全部 `POSITION` 的包围盒：x 在 −0.6…0.6，y 在 −0.02…2.0，z 在 −0.6…0.6；`min y` 等于 0（误差 1e-6）；材质 `3` 的顶点里有 `z > 0.36` 的，没有 `z < -0.36` 的（灯箱面板和滚轮窗在正面）。
- 绕向：每个图元的有向体积 `sum(dot(a, cross(b, c))) / 6` 大于 0；每个三角形的 `cross(b - a, c - a)` 归一化后和顶点法线的点积大于 0.99。
- 逐部件的绕向：在每个图元里按位置焊接顶点后，每条无向边恰好被两个三角形各走一次、方向相反（封闭且朝向一致）；每个连通部件的有向体积大于 0。单独一个部件或一个面连法线一起翻，这两条要能抓住。
- 节点：有一个叫 `LightPoint`、`translation == [0, 1.45, 0.1]`、没有网格；网格节点没有旋转和缩放。
- 图标：PNG 签名，`IHDR` 里宽高都是 256，文件不超过 512 KB。

- [ ] **Step 2: 跑一遍确认失败**

Run: 模型检查
Expected: `MODEL_FAIL`，第一条是 `slot_machine.glb` 不存在。

- [ ] **Step 3: 写三个生成脚本，跑到通过**

Run: 生成模型 → 生成图标 → 模型检查 → 模型预览图
Expected: `MODEL_OK <三角面数> <顶点数>`、`ICON_OK`、`MODEL_OK`、`PREVIEW_OK …slot_machine_preview.png`。三角面数不超过 250。

- [ ] **Step 4: 确认生成是确定的**

```bash
cd "E:/Game/Mod/survivallog-workshop-mods" && sha256sum mods/lucky_slots/models/slot_machine.glb && uv run --no-project python tools/slots_gen_model.py >/dev/null && sha256sum mods/lucky_slots/models/slot_machine.glb
```

Expected: 两行哈希相同。

- [ ] **Step 5: 把预览图交给用户看**

用读图工具打开 `docs/lucky_slots/prototype/slot_machine_preview.png`，确认看得出是立式机台、三个亮窗、右侧摇杆。不像就调 Task 3 Interfaces 表里的部件尺寸，重跑 Step 3 到 Step 4。

---

### Task 4: 结果表与抽签

**Files:**
- Create: `mods/lucky_slots/scripts/slots/table.lua`
- Test: `tests/lucky_slots/test_table.lua`

**Interfaces:**
- Produces：
  - `T.COST`、`T.TOTAL`、`T.SYMBOLS`、`T.TRIPLE_W`、`T.TRIPLE_PAY`：值见全局约束。
  - `T.PAIR_W`、`T.PAIR_PAY`：`3000`、`50`。
  - `T.PAIR_SYMBOL_W = { 0, 10, 20, 80, 150, 240 }`（合计 500）：「两个相同」露出哪一对，XO 永远不成对。
  - `T.roll(r)`：`r` 是 0–9999 的整数。返回 `{ kind = "triple", sym = <1..6>, pay = <奖金> }`、`{ kind = "pair", pay = 50 }` 或 `{ kind = "lose", pay = 0 }`。三个一样的区间按累加权重：`0–19`、`20–49`、`50–109`、`110–249`、`250–489`、`490–939`；`940–3939` 是两个相同；`3940–9999` 未中。它不调 `math.random`，随机数由调用方传进来。
  - `T.reels(outcome)`：返回 `{ a, b, c }` 三个物品 ID，给滚轮演。三个一样：三个都是它。两个相同：`math.random(1, 500)` 按 `PAIR_SYMBOL_W` 的累加选一对（`1–10` 西瓜、`11–30` 葡萄、`31–110` 香蕉、`111–260` 苹果、`261–500` 草莓），`math.random(1, 3)` 选位置（`1` 是 `s s o`，`2` 是 `s o s`，`3` 是 `o s s`），`math.random(1, 5)` 在除它以外的五个里按顺序选第三个图案 `o`。未中：`math.random(1, 6)`、`math.random(1, 5)`、`math.random(1, 4)` 依次从剩下的人里选，三个互不相同。

- [ ] **Step 1: 写失败的测试** `tests/lucky_slots/test_table.lua`

```lua
local T = require("slots.table")
eq(T.COST, 50); eq(T.TOTAL, 10000)
eq(T.SYMBOLS[1], 2915, "XO"); eq(T.SYMBOLS[6], 2533, "草莓")
deep(T.SYMBOLS, { 2915, 2539, 2551, 2125, 2127, 2533 }, "六个图案按贵到贱")
deep(T.TRIPLE_W, { 20, 30, 60, 140, 240, 450 }, "三个一样的权重")
deep(T.TRIPLE_PAY, { 5000, 2000, 800, 300, 150, 100 }, "三个一样的奖金")
deep(T.PAIR_SYMBOL_W, { 0, 10, 20, 80, 150, 240 }, "两个相同露出一对的权重")
eq(T.PAIR_W, 3000); eq(T.PAIR_PAY, 50)

reset(); stub.random = { 7 }
for _, r in ipairs({ 0, 20, 50, 110, 250, 490, 940, 3940, 9999 }) do T.roll(r) end
eq(#stub.random, 1, "roll 不抽随机数")

local function sym(r) return (T.roll(r)).sym end
eq(sym(19), 1, "0 到 19 是三个 XO"); eq(T.roll(19).pay, 5000)
eq(sym(20), 2, "20 起是西瓜"); eq(sym(49), 2)
eq(sym(50), 3); eq(sym(109), 3)
eq(sym(110), 4); eq(sym(249), 4)
eq(sym(250), 5); eq(sym(489), 5)
eq(sym(490), 6); eq(sym(939), 6)
eq(T.roll(940).kind, "pair"); eq(T.roll(3939).kind, "pair"); eq(T.roll(940).pay, 50)
eq(T.roll(3940).kind, "lose"); eq(T.roll(9999).kind, "lose"); eq(T.roll(9999).pay, 0)

local w, ev = T.PAIR_W, T.PAIR_W * T.PAIR_PAY
for i = 1, 6 do w = w + T.TRIPLE_W[i]; ev = ev + T.TRIPLE_W[i] * T.TRIPLE_PAY[i] end
eq(T.TOTAL - w, 6060, "未中占 6060")
eq(ev / T.TOTAL, 48.1, "平均回报 48.1，小于 50")
local tw = 0; for i = 1, 6 do tw = tw + T.TRIPLE_W[i] end
eq(tw, 940, "三个一样的权重合计"); eq(tw / T.TOTAL, 0.094, "三个一样 9.4%")

local seed, n, triple, total = 20261222, 1000000, 0, 0
local function rnd() seed = seed * 48271 % 2147483647; return seed end
for _ = 1, n do
  local o = T.roll(rnd() % 10000)
  total = total + o.pay
  if o.kind == "triple" then triple = triple + 1 end
end
eq(math.abs(triple / n - 0.094) < 0.002, true, "模拟一百万次：三个一样的频率")
eq(math.abs(total / n - 48.1) < 0.5, true, "模拟一百万次：平均回报")

local args = {}
local real_random = math.random
math.random = function(m, n) args[#args + 1] = { m, n }; return real_random(m, n) end

reset()
stub.random = { 99, 99, 99 }
deep(T.reels(T.roll(0)), { 2915, 2915, 2915 }, "三个 XO 原样显示")
eq(#stub.random, 3, "三个一样时不抽随机数")
stub.random = { 261, 2, 1, 99 }
deep(T.reels(T.roll(940)), { 2533, 2915, 2533 }, "两个相同：一对草莓夹一个 XO")
eq(#stub.random, 1, "两个相同正好抽三次"); eq(stub.random[1], 99, "哨兵还在")
deep(args, { { 1, 500 }, { 1, 3 }, { 1, 5 } }, "两个相同的抽取范围")
args = {}
stub.random = { 10, 3, 5 }
deep(T.reels(T.roll(940)), { 2533, 2539, 2539 }, "两个相同：一对西瓜，第三个是草莓")
stub.random = { 11, 1, 1 }
deep(T.reels(T.roll(940)), { 2551, 2551, 2915 }, "11 起是葡萄")
stub.random = { 31, 1, 1 }
deep(T.reels(T.roll(940)), { 2125, 2125, 2915 }, "31 起是香蕉")
stub.random = { 111, 1, 1 }
deep(T.reels(T.roll(940)), { 2127, 2127, 2915 }, "111 起是苹果")
stub.random = { 500, 1, 1 }
deep(T.reels(T.roll(940)), { 2533, 2533, 2915 }, "500 还是草莓")
stub.random = { 261, 1, 3 }
deep(T.reels(T.roll(940)), { 2533, 2533, 2551 }, "第三个图案取剩下里的第 3 个")
args = {}
stub.random = { 4, 2, 3, 99 }
deep(T.reels(T.roll(3940)), { 2125, 2539, 2127 }, "未中：三个互不相同")
eq(#stub.random, 1, "未中正好抽三次"); eq(stub.random[1], 99, "哨兵还在")
deep(args, { { 1, 6 }, { 1, 5 }, { 1, 4 } }, "未中的抽取范围")
math.random = real_random
eq(T.PAIR_SYMBOL_W[1], 0, "XO 永远不成对")
local s = 0; for i = 1, 6 do s = s + T.PAIR_SYMBOL_W[i] end; eq(s, 500)
```

- [ ] **Step 2: 跑一遍确认失败**

Run: Lua 测试
Expected: `FAIL test_table.lua`，原因是找不到 `slots/table.lua`。

- [ ] **Step 3: 写 `table.lua`，跑到通过**

Run: Lua 测试
Expected: `PASS test_table.lua`。

---

### Task 5: 一次摇奖的结算

**Files:**
- Create: `mods/lucky_slots/scripts/slots/spin.lua`
- Test: `tests/lucky_slots/test_spin.lua`

**Interfaces:**
- Consumes：Task 1 的 `act`、`timed`、`stub.money`、`stub.given`、`stub.random`；Task 4 的 `T.roll`、`T.COST`。
- Produces：
  - `S.go()`：必须在玩家操作里调。依次判断：`time.phase()` 不是 `"pre"` 返回 `nil, "closed"`；正在滚动返回 `nil, "busy"`；不免费且钱不够返回 `nil, "poor"`。然后先收钱：免费就把 `store` 的 `slots_free` 置 `0`，否则 `money.pay(T.COST)`，扣不成返回 `nil, "poor"`（钱不够）或 `nil, "blocked"`（被挡）。收成了再抽 `T.roll(math.random(0, 9999))`；奖金大于 0 就 `money.give(pay)`，没给成在结果上标 `unpaid = true`。结果带 `free` 字段。最后置滚动标志，返回结果。整个过程只调一次 `math.random`，而且一定在收成钱之后。
  - `S.is_spinning()`、`S.finish()`（解除滚动标志）、`S.reset()`（解除滚动标志；窗口打开时调）、`S._reset()`（同 `reset`，给沙盒）。
  - `S.is_free()`：`store.get("slots_free") ~= 0`，没有记录算免费。

- [ ] **Step 1: 写失败的测试** `tests/lucky_slots/test_spin.lua`

```lua
local S = require("slots.spin")
local function n(name) return #called(name) end
local args, order = {}, {}
local real_random, real_pay, real_give = math.random, money.pay, money.give
math.random = function(m, v)
  args[#args + 1] = { m, v }; order[#order + 1] = "roll"; return real_random(m, v)
end
money.pay = function(k) order[#order + 1] = "pay"; return real_pay(k) end
money.give = function(k) order[#order + 1] = "give"; return real_give(k) end

reset(); eq(S.is_free(), true, "没有记录算免费"); store.set("slots_free", 0); eq(S.is_free(), false)

reset(); stub.phase = "post"; stub.money = 500; stub.random = { 3940, 99 }
local o, why = act(S.go)
eq(o, nil, "灾后不摇"); eq(why, "closed"); eq(stub.money, 500); eq(#stub.random, 2, "不消耗随机数"); eq(#args, 0)

reset(); stub.money = 49; store.set("slots_free", 0); stub.random = { 99 }
o, why = act(S.go)
eq(o, nil, "钱不够不摇"); eq(why, "poor"); eq(stub.money, 49, "一分不扣"); eq(n("money.pay"), 0)
eq(#stub.random, 1, "钱不够时不抽结果"); eq(#args, 0)

reset(); stub.money = 50; store.set("slots_free", 0); stub.random = { 3940, 99 }
o, why = act(S.go)
eq(o.kind, "lose", "正好 50 能摇"); eq(stub.money, 0); eq(n("money.pay"), 1); eq(n("money.give"), 0)
eq(S.is_spinning(), true); eq(#stub.random, 1, "只抽一次"); deep(args, { { 0, 9999 } }, "抽取范围")
args = {}
o, why = act(S.go)
eq(o, nil, "滚动中不接单"); eq(why, "busy"); eq(n("money.pay"), 1, "不扣第二次"); eq(stub.money, 0); eq(#args, 0, "滚动中不抽结果")

reset(); stub.money = 200; stub.random = { 3940, 99 }
o = act(S.go)
eq(o.free, true, "没有记录时第一次免费"); eq(stub.money, 200, "免费不扣钱"); eq(n("money.pay"), 0)
eq(store.get("slots_free"), 0, "用掉后记下")
stub.random = { 3940, 99 }; S.finish()
o = act(S.go)
eq(o.free, false); eq(stub.money, 150, "第二次照常扣钱")

reset(); stub.money = 0; stub.random = { 940 }; order = {}
o = act(S.go)
eq(o.kind, "pair"); eq(n("money.give"), 1, "免费摇中奖照发"); eq(stub.money, 50)
deep(order, { "roll", "give" }, "免费摇不扣钱")

reset(); stub.money = 100; store.set("slots_free", 0); stub.random = { 0, 99 }; order = {}
o = act(S.go)
eq(o.kind, "triple"); eq(o.sym, 1); eq(o.pay, 5000); eq(stub.money, 5050); eq(called("money.give")[1][1], 5000)
eq(o.unpaid, nil, "发成了不标 unpaid"); eq(#stub.random, 1, "只抽一次")
deep(order, { "pay", "roll", "give" }, "收费摇的顺序：扣钱、抽结果、发奖")

reset(); stub.money = 100; store.set("slots_free", 0); stub.given = 199000; stub.random = { 0 }
o = act(S.go)
eq(o.unpaid, true, "额度不够时发不出"); eq(stub.money, 50, "扣掉的钱不退"); eq(n("money.give"), 1, "只试一次")

reset(); stub.money = 100; store.set("slots_free", 0); stub.random = { 3940, 99 }
o, why = timed(S.go)
eq(o, nil, "定时器里不能扣钱"); eq(why, "blocked"); eq(stub.money, 100)
eq(S.is_spinning(), false, "扣不成不置滚动标志"); eq(#stub.random, 2, "扣钱被挡时不抽结果")

reset(); stub.money = 100; store.set("slots_free", 0); stub.random = { 3940, 99 }
act(S.go); eq(S.is_spinning(), true); S.finish(); eq(S.is_spinning(), false, "演完解除滚动")
act(S.go); eq(S.is_spinning(), true); S.reset(); eq(S.is_spinning(), false, "窗口打开时解除滚动")

reset(); stub.money = 100; store.set("slots_free", 0); stub.random = { 3940, 99 }
act(S.go); stub.phase = "post"
o, why = act(S.go)
eq(o, nil, "演出中灾难到来"); eq(why, "closed"); eq(n("money.pay"), 1, "不再扣钱")

reset(); stub.given = 199000; stub.random = { 0, 99 }
o = act(S.go)
eq(o.free, true); eq(o.unpaid, true, "免费摇的奖金发不出"); eq(store.get("slots_free"), 0, "免费次数照样用掉")
math.random, money.pay, money.give = real_random, real_pay, real_give
```

- [ ] **Step 2: 跑一遍确认失败**

Run: Lua 测试
Expected: `FAIL test_spin.lua`，原因是找不到 `slots/spin.lua`。

- [ ] **Step 3: 写 `spin.lua`，跑到通过**

Run: Lua 测试
Expected: `PASS test_spin.lua`。

---

### Task 6: 滚轮动画、特效、音效

**Files:**
- Create: `mods/lucky_slots/scripts/slots/reels.lua`
- Test: `tests/lucky_slots/test_reels.lua`

**Interfaces:**
- Consumes：Task 4 的 `T.reels`、`T.SYMBOLS`；Task 5 的 `S.finish`；Task 1 的 `act`、`tick`、`run_timers`、`pending_count`。
- Produces：
  - `R.TICK_MS = 80`、`R.STOPS = { 12, 15, 18 }`、`R.TAG = "spin"`。
  - `R.start(win, outcome)`：玩家点击里调。先把帧数清零，再 `T.reels(outcome)` 定下最终图案，再给三个滚轮各放一个随机图案；`ui.set(win, "ready", false)`；免费的那次 `ui.set(win, "msg", 6)`，否则置 `0`；`sound.play("official:coin")`；挂 `ui.after(win, 80, "spin")`。
  - `R.on_timer(e)`：定时器到点里调，`e.win` 是窗口。帧数加一；还没到停的帧的滚轮换一个随机图案，到了的放最终图案；每帧只挂一个定时器。第 18 帧之后不再挂，结算表现：
    - 没中：`msg` 置 `1`，`sound.play("official:cancel")`。
    - 两个相同：`msg` 置 `2`、`prize` 置 `50`，`ui.fx(win, "flash", { color = "gold" })`，`sound.play("official:confirm")`。
    - 三个相同（不是 XO）：`msg` 置 `3`、`prize` 置奖金，`ui.fx(win, "coins", { level = "m" })`，`sound.play("official:reward")`。
    - 三个 XO：`msg` 置 `4`、`prize` 置奖金，`ui.fx(win, "coins", { level = "l" })`、`ui.fx(win, "confetti", { level = "l" })`、`ui.play(win, "rays", { color = "gold" })`，`sound.play("official:reward")`。
    - 结果带 `unpaid`：`msg` 改置 `7`。
    - 最后调 `S.finish()`，`ui.set(win, "ready", true)`。
  - `R.reset()`、`R._reset()`：把帧数清零。

- [ ] **Step 1: 写失败的测试** `tests/lucky_slots/test_reels.lua`

```lua
local T, R, S = require("slots.table"), require("slots.reels"), require("slots.spin")
local W = "slot_machine"
local finishes = 0
local real_finish = S.finish
S.finish = function() finishes = finishes + 1; return real_finish() end
local pays, gives = 0, 0
local real_pay, real_give = money.pay, money.give
money.pay = function(k) pays = pays + 1; return real_pay(k) end
money.give = function(k) gives = gives + 1; return real_give(k) end
on_ui_hook = function(e) R.on_timer(e) end
local function last(path) return last_set(W, path) end
local function fx()
  local t = {}
  for _, c in ipairs(called("ui.fx")) do t[#t + 1] = c[2] .. ":" .. tostring(c[3].level) end
  return table.concat(t, ",")
end
local function reels() return { last("reel1")[1].item, last("reel2")[1].item, last("reel3")[1].item } end
local function start(r) act(function() R.start(W, T.roll(r)) end) end
local function sound() return called("sound.play")[#called("sound.play")][1] end
local function ticks(k) for _ = 1, k do tick() end end

reset(); finishes = 0; start(3940)
eq(pending_count(), 1, "挂上第一个定时器"); eq(called("ui.after")[1][2], 80); eq(called("ui.after")[1][3], "spin")
eq(sound(), "official:coin", "摇的时候响付钱声"); eq(last("ready"), false, "滚动中置灰"); eq(last("msg"), 0)
ticks(5)
eq(pending_count(), 1, "每帧只留一个"); eq(last("msg"), 0, "滚动中不显示结果"); eq(finishes, 0, "没演完不调 finish")
eq(run_timers(), 13, "一共 18 帧"); eq(#called("ui.after"), 18)
eq(pays, 0, "定时器里不扣钱"); eq(gives, 0, "定时器里不发钱"); eq(last("msg"), 1, "没中"); eq(last("ready"), true, "演完恢复")
eq(sound(), "official:cancel"); eq(fx(), ""); eq(finishes, 1, "演完调一次 finish")

reset(); finishes = 0; start(20)
ticks(11); deep(reels(), { 2915, 2915, 2915 }, "第 11 帧三个都还在转")
tick(); deep(reels(), { 2539, 2915, 2915 }, "第一个滚轮第 12 帧停")
ticks(3); deep(reels(), { 2539, 2539, 2915 }, "第二个滚轮第 15 帧停")
eq(last("msg"), 0, "没演完不显示结果"); eq(finishes, 0)
eq(run_timers(), 3, "到第 18 帧结束")
deep(reels(), { 2539, 2539, 2539 }, "三个西瓜"); eq(last("msg"), 3); eq(last("prize"), 2000)
eq(fx(), "coins:m"); eq(sound(), "official:reward"); eq(finishes, 1)

reset(); finishes = 0; for i = 1, 45 do stub.random[i] = 2 end; start(0); run_timers()
deep(reels(), { 2915, 2915, 2915 }, "三个 XO"); eq(last("msg"), 4); eq(last("prize"), 5000)
eq(fx(), "coins:l,confetti:l"); eq(called("ui.play")[1][2], "rays", "大奖换放射光"); eq(sound(), "official:reward")

reset(); finishes = 0; stub.random = { 1, 1, 1 }; start(940); run_timers()
deep(reels(), { 2539, 2539, 2915 }, "两个相同"); eq(last("msg"), 2); eq(last("prize"), 50)
eq(fx(), "flash:nil"); eq(sound(), "official:confirm")

reset(); finishes = 0; local o = T.roll(20); o.unpaid = true
act(function() R.start(W, o) end); run_timers()
eq(last("msg"), 7, "发不出奖金时提示第 7 种"); eq(fx(), "coins:m", "特效照播")

reset(); finishes = 0; local o = T.roll(3940); o.free = true
act(function() R.start(W, o) end)
eq(last("msg"), 6, "免费的那次滚动中提示免费"); run_timers()
eq(finishes, 1, "没中的演完也调一次 finish")

reset(); finishes = 0; start(20); run_timers(); start(20)
eq(pending_count(), 1, "第二次摇重新挂定时器")
eq(run_timers(), 18, "第二次摇还是 18 帧"); eq(finishes, 2)
S.finish = real_finish
money.pay, money.give = real_pay, real_give
```

- [ ] **Step 2: 跑一遍确认失败**

Run: Lua 测试
Expected: `FAIL test_reels.lua`，原因是找不到 `slots/reels.lua`。

- [ ] **Step 3: 写 `reels.lua`，跑到通过**

Run: Lua 测试
Expected: `PASS test_reels.lua`。

---

### Task 7: 窗口模块与入口

**Files:**
- Create: `mods/lucky_slots/scripts/slot_machine.lua`
- Create: `mods/lucky_slots/scripts/main.lua`
- Test: `tests/lucky_slots/test_main.lua`

**Interfaces:**
- Consumes：Task 5 的 `S.go`、`S.reset`、`S.is_free`、`S.is_spinning`；Task 6 的 `R.start`、`R.on_timer`、`R.reset`、`R.TAG`；Task 1 的 `click`、`open_window`、`tick`、`run_timers`、`fire`、`reload_main`。
- Produces：
  - `main.lua` 只做一件事：顶层订阅 `game_start`，处理函数里 `store.set("slots_free", 1)`。不写别的语句，末尾也不写 `return`。
  - 窗口模块的 `M.on_ui(e)`：
    - `e.open`：调 `S.reset()`、`R.reset()`；`msg` 置 `0`、`prize` 置 `0`；三个滚轮都放苹果 `2127`；然后调 `sync()`。
    - `e.timer`：`e.node == R.TAG` 时调 `R.on_timer(e)`。别的标签忽略。
    - `e.node` 是 `"spin"` 或 `"spin_free"`：调 `S.go()`。没抽成时只有 `why == "poor"` 才 `ui.set(win, "msg", 5)`，然后返回。抽成了先调 `sync()`，再 `R.start(e.win, 结果)`。
  - `sync()`：`ui.set(win, "free", S.is_free())`；`ui.set(win, "ready", time.phase() == "pre" and not S.is_spinning())`。
  - `M._reset()`：调 `S.reset()` 和 `R.reset()`。
  - 从不调 `ui.open`。

- [ ] **Step 1: 写失败的测试** `tests/lucky_slots/test_main.lua`

```lua
local function last(path) return last_set("slot_machine", path) end
local function n(name) return #called(name) end

reset()
open_window()
eq(last("msg"), 0); eq(last("prize"), 0); eq(last("free"), true, "没有记录时第一次免费"); eq(last("ready"), true)
eq(last("reel1")[1].item, 2127, "打开时三个滚轮显示苹果"); eq(last("reel2")[1].item, 2127); eq(last("reel3")[1].item, 2127)
eq(pending_count(), 0)

reload_main(); fire("game_start", {})
eq(store.get("slots_free"), 1, "新开局重置免费")
store.set("slots_free", 0); fire("game_start", {}); eq(store.get("slots_free"), 1, "再开一轮还是免费")

reset(); stub.money = 200; store.set("slots_free", 0); stub.random = { 3940, 4, 2, 3 }
open_window(); eq(last("free"), false, "用过之后显示收费按钮")
click("spin")
eq(stub.money, 150, "扣了 50"); eq(n("money.pay"), 1); eq(last("ready"), false, "滚动中置灰"); eq(pending_count(), 1)
click("spin")
eq(stub.money, 150, "连点不重复扣"); eq(n("money.pay"), 1); eq(pending_count(), 1, "也不多挂定时器")
eq(last("msg"), 0, "滚动中连点不提示")
run_timers()
eq(last("msg"), 1, "没中"); eq(last("ready"), true); eq(#stub.random, 0, "随机数全部用完")

reset(); stub.money = 0; stub.random = { 3940, 4, 2, 3 }
open_window(); click("spin_free")
eq(stub.money, 0, "免费不扣钱"); eq(store.get("slots_free"), 0); eq(last("msg"), 6, "滚动中提示这一次免费")
run_timers(); eq(last("free"), false, "之后不再免费")

reset(); stub.money = 49; store.set("slots_free", 0)
open_window(); click("spin")
eq(last("msg"), 5, "钱不够"); eq(stub.money, 49); eq(pending_count(), 0)

reset(); stub.phase = "post"; stub.money = 500
open_window(); eq(last("ready"), false, "灾后置灰")
click("spin"); eq(stub.money, 500); eq(n("money.pay"), 0); eq(pending_count(), 0, "灾后点了什么都不发生")
eq(last("msg"), 0, "灾后点了什么都不提示")

reset(); stub.money = 500; store.set("slots_free", 0); stub.random = { 3940, 4, 2, 3 }
open_window(); click("spin")
for _ = 1, 5 do tick() end
open_window()
eq(last("ready"), true, "滚动中关窗再开，按钮恢复"); eq(pending_count(), 0, "旧定时器作废")
eq(last("msg"), 0)

reset(); stub.money = 500; store.set("slots_free", 0)
open_window(); click("paytable")
eq(n("money.pay"), 0, "奖励一览按钮没有脚本动作，脚本什么都不做")
eq(#stub.ui_open, 0, "从不自己弹窗")
```

- [ ] **Step 2: 跑一遍确认失败**

Run: Lua 测试
Expected: `FAIL test_main.lua`，原因是找不到 `slot_machine.lua`。

- [ ] **Step 3: 写两个 Lua 文件，跑到通过**

Run: Lua 测试，然后数据检查
Expected: `5 passed, 0 failed`；`DATA_OK`（数据检查这时会查到五个 Lua 文件的行数和命名）。

---

### Task 8: 官方校验、部署、实测清单

游戏开着时 Step 2 起做不了：停下报告用户，不等待。

**Files:**
- Create: `docs/lucky_slots/manual-checks.md`
- Modify（可能）：`mods/lucky_slots/data/slots_furniture.json`、`tests/lucky_slots/test_data.py`、`docs/lucky_slots/lucky-slots-adr.md`
- Deploy: `E:\SteamLibrary\steamapps\common\Survival Log\Mods\lucky_slots\`（整个文件夹）
- Temporary: `<游戏>\steam_appid.txt`（只在脚本运行期间存在）
- Generated（游戏写的）：`<游戏>\Mods\mod_report.txt`、`mod_report.json`

**Interfaces:**
- Consumes：前 7 个任务的全部产物。
- Produces：一份过得了官方校验的 Mod，和一份进游戏实测清单。

- [ ] **Step 1: 全部自动检查跑一遍**

Run: Lua 测试 → 数据检查 → 模型检查 → 离线 schema
Expected: `5 passed, 0 failed`；`DATA_OK`；`MODEL_OK`；`SCHEMA_OK 3`

- [ ] **Step 2: 确认游戏已关，再跑官方校验**

`Get-Process -Name SurvivalLog` 没有输出才能继续。

Run: 官方校验（Bash 超时设 600000 ms）
Expected: `VALIDATE_EXIT=0`

再到 `E:\SteamLibrary\steamapps\common\Survival Log\Mods\mod_report.txt` 里找 `lucky_slots`，逐项核对：

- `Status: loaded`，下面没有 `Problems`。
- `Scripts:` 那一行含 `api 10` 和 `5 file(s)`。校验模式不运行脚本，`not loaded` 是正常的。
- 家具一行是 `furniture 1`，没有跳过。
- 找带 `light` 的行：如果写着 `light` 被忽略、或和 `openWindow` 不能同写，就从 `slots_furniture.json` 删掉 `light`，同步删 `test_data.py` 里 `FURNITURE` 的那一项，在 ADR 末尾补一条记录，然后回到 Step 1。没有这样的行就保留。
- `Resources` 一节里机台模型的尺寸没有超范围。

- [ ] **Step 3: 部署到游戏目录**

```powershell
Copy-Item -Recurse -Force 'E:\Game\Mod\survivallog-workshop-mods\mods\lucky_slots' 'E:\SteamLibrary\steamapps\common\Survival Log\Mods\'
```

拷完用 `diff -rq` 核对仓库份和游戏目录里那份逐字节一致，再跑一次 `tools\validate.ps1 -ModFolder lucky_slots -Deployed`，同样要 `VALIDATE_EXIT=0`。游戏目录里那份会盖过 `-modpath` 那份，所以校验要以它为准。

- [ ] **Step 4: 确认 `steam_appid.txt` 已删除**

```bash
ls "E:/SteamLibrary/steamapps/common/Survival Log/steam_appid.txt" 2>&1
```

Expected: `No such file or directory`

- [ ] **Step 5: 写实测清单**

照 `docs/champagne_heiress/manual-checks.md` 的结构写 `docs/lucky_slots/manual-checks.md`：

- 「准备」：部署和校验的两条命令；改数据要重启、只改脚本开着开发者模式读一次档就生效；在 Mod 管理里打开开发者模式；用专门的测试存档；第一次启用要在 Mod 管理页确认含脚本的 Mod。
- 「日志在哪」：`%USERPROFILE%\AppData\LocalLow\LLS\SLGame\Player.log`；脚本报错看 `mod_report_runtime.txt` 里 `lucky_slots` 那一节。
- 「A. 要进游戏确认的事」：spec「补充说明」的八条，每条写做什么、看什么。第 1 条（灯和开窗按钮）在校验报告里已经有答案时写成「已确认」。
- 「B. 功能验收」：spec「要覆盖的部分」逐条变成勾选项，八种结果各验一次。
- 「做完以后」：向用户汇报校验报告里 `lucky_slots` 那一节的原文，和八条探针的结果。

- [ ] **Step 6: 提交检查点**（按全局约束，用户要求时才提交）

---

## 实施后的同步记录（2026-12-23）

八个任务和终审修复波都已完成。执行中下面这些写法改了，以代码和测试为准，正文没有逐处重写：

- 窗口数据多了一行 `msg` 为 0 时显示的占位提示，`test_data.py` 查 `msg` 的循环是 0 到 7。
- `R.start` 里免费那一次播 `official:click`，不播付钱音。
- `R` 的收尾顺序改成：先写 `msg`、`prize`、调 `S.finish()`、写 `ready`，再播特效和音效。
- `test_reels.lua` 多了几组断言（特效报错不挡结果、免费音效、`money` 调用计数、三个 XO 那组的随机队列是 46 个）。
- 实测清单多了一小节 A2（现金那一行刷不刷新），「准备」「做完以后」和第一道门槛里有几处文字按手册改准了。
- Git Bash 里调用校验脚本的路径要加单引号：`-File 'tools\validate.ps1'`。

## 换模型后的同步记录（2026-12-25）

用户看了脚本生成的机台觉得没法看，要求换成网上开源免费的模型，选了 Sketchfab 上的「Casion slot-machine」（CC BY 4.0）。记为 ADR-013，取代 ADR-007。计划正文没有逐处重写，下面这些以代码和测试为准：

- `mods/lucky_slots/models/slot_machine.glb` 换成转换后的开源模型，图标换成从模型渲染的 256 像素透明 PNG。数据、脚本、窗口都没动。
- 新增两个工具：`tools/slots_import_model.py` 把下载的 GLB 转成游戏格式（烘平节点变换、缩放 0.9、原点移到底面中心、贴图压到 1024、加 `LightPoint`）；`tools/slots_render.py` 用仓库里的便携版 Blender 渲染对照图和图标。Task 3 里生成方块机台和图标的两个脚本，连同旧的预览脚本，移到了 `docs/lucky_slots/model-candidates/_old_script_model/`。
- `mod.json` 的中英文简介各加了一段署名。
- `tests/lucky_slots/test_model.py` 重写：不再写死旧机台的 4 个材质和灯点坐标，改成照资源手册第 9、10 节和 7.1 节查：容器、禁用的写法、整数类型的字段、嵌入图片的格式和边长、各类上限、按节点变换算出的实际包围盒、原点在底面中心、法线和绕向一致、每个连通部件朝外、`LightPoint` 在槽位范围内、除它以外没有节点带变换。读 GLB 和矩阵运算拆在同目录的 `glb_reader.py`。
- 换模型后 Khronos 官方 glTF 校验器（`sdk/gltf-validator/`，不入 git）0 错误 0 警告。游戏关掉后对游戏目录那份跑了带 `-Deployed` 的官方校验，`VALIDATE_EXIT=0`、`Status: loaded`、无 `Problems`、无 `Resources`、10000 个三角面、贴图 0.7 MB。

## 滚轮改成画布动画后的同步记录（2026-12-25）

用户看了第一版的滚轮（三个物品格每 80 毫秒换一张图）说「动画就这？？」，要求上网找做法重做。记为 ADR-014。计划正文里 Task 6 写的滚轮做法已经作废，以代码和测试为准：

- 窗口里的三个物品格换成一块 640 × 230 的画布，数据里写死面板的底图，脚本每 33 毫秒重画滚轮、灯泡、拉杆。
- 脚本多了三个模块：`slots/cabinet.lua`（几何和配色）、`slots/paint.lua`（绘制）、`slots/reels.lua`（重写：加速、匀速、减速、回弹，三个滚轮 1.1、1.5、1.9 秒依次停，前两个成对时第三个多转 0.9 秒）。`slots/table.lua` 的 `reels` 改为返回图案序号，不再返回物品编号。
- `mod.json` 的 `api` 从 10 升到 11。
- 六个图案和一张光晕图由 `tools/slots_gen_symbols.py` 生成到 `icons/sym_*.png`；`tools/slots_preview_canvas.py` 在游戏外把每一帧画成连拍图。
- 测试：`tests/lucky_slots/ops_check.lua` 按官方规则校验脚本写的每一条画布指令；`env.lua` 里 `ui.set` 写 `art` 时自动调用，并多了 `payline`、`at_line`、`art_count`、`pending_tag`、`run_spin`、`click_cell` 几个 helper；`test_reels.lua` 重写（111 条断言），`test_main.lua`、`test_table.lua` 跟着改；画布和图标的检查拆在 `tests/lucky_slots/canvas_check.py`，`test_data.py` 引用它。

## 用户进游戏看过之后的三处改动（2026-12-25）

1. **灯太亮**。光点 (0, 1.42, 0.05) 在灯箱面外 3 厘米，灯箱被照成一片白。用射线法量出机台实体在各个高度的截面，把光点改到实体内部离表面最远的 (0, 0.40, −0.05)（约 28 厘米），`light.preset` 从 `floor_lamp` 换成 `table_lamp`。模型只有 `LightPoint` 节点变了，几何和贴图逐字节不变。
2. **点摇杆触发**。场景里的 3D 机台只能整件点，游戏不支持点模型零件；改的是窗口面板上的摇杆。画布加 `hit`（16 × 8 格）和 `tip`，`R.on_click` 判断格子，`slot_machine.lua` 把它并进摇奖入口。为了让点击不被作废，空闲时不再重画：灯常亮，去掉一直跑的灯泡定时器，中奖高亮改成挂一个 2.56 秒的定时器后熄灭。
3. **奖励一览**。改成一块纯数据的画布表格（`prizes`，640 × 462）：标题三栏，八行（概率、奖金），金框标大奖，下面三行汇总。记为 ADR-015。数据检查拦住过一句 66 个字符的英文（画布文字上限 64）。

## 用户第二次进游戏之后的三处改动（2026-12-25）

1. **跟着鼠标跑的黄色小方框**。那是可点画布自带的悬停格子高亮，关不掉。画布的 `hit` 从 16 × 8 改成 1 × 1，整块面板成一个格子，高亮的是整块面板；点面板任何位置都等于摇一次。
2. **一点摇杆现金就跳**。官方规定定时器里不能动钱，滚轮停稳那一下发不了。改成：三个相同的奖金在点击那一下记进存储 `slots_prize`，摇完出现「收下奖金」按钮，点了才发（`S.claim`，玩家的点击里可以动钱）。两个相同的 $50 仍当场退回。记为 ADR-016，ADR-005 部分修订。
3. **中奖不醒目**。八行小字换成一张常驻的结果卡片（`row` 带底色和边框，九个 `title` 样式的文本按 `msg` 切换，都有 `id`），每次摇完 `ui.fx` 弹一下；三个相同摇完时灯箱标题换成奖金数字，领完换回。

跟着改的：`slots/spin.lua` 多了 `prize`、`claim`、`sync`，`S.go` 在有奖金没领时返回 `pending`；窗口路径多了 `pending`（待领金额，`has` 即大于 0 时显示「收下奖金」）；`msg` 多了第 8 种「已到账」，第 7 种改成「先记着，额度恢复后再来领」。

## 结果提示分等级（2026-12-25）

用户要求按结果大小分级提示。记为 ADR-017：

- 没中、两个相同：`hint.show` 飘字，文案在 `data/slots_texts.json`（`texts` 块）；主窗口卡片里的 `r_lose`、`r_pair` 删掉，这两种情况 `msg` 回到 0。
- 三个相同：点「收下奖金」时 `ui.open("slot_result", { prize, sym })`，纯数据窗口。
- 三个 XO：`ui.open("slot_jackpot", { prize })`，带 `backdrop`（`textures/jackpot_bg.jpg`，`tools/slots_gen_backdrop.py` 生成）和 `ambience: rays`，脚本 `slot_prize.lua` 在打开时播金币、彩纸、闪光和音效。开窗只能传窗口里用到的路径，所以不传 `sym`。
- `slots/spin.lua` 多存一个 `slots_sym`（三个 XO 以外被记下的 $50 记 0，不弹窗），`S.claim` 返回金额和图案序号。
- `slots_windows.json` 这次是用脚本整体重写的，格式变成了每行一个字段的缩进样式；内容没有变，只是不再是以前的紧凑写法。
- 测试：Lua 388 条断言；数据检查多了两个弹窗、文案块、全屏背景图的规则；`canvas_check.py` 多了 `image_size`。

## 界面收尾：面板不可点、现金由脚本显示、重排与文案（2026-12-25）

记为 ADR-018，计划正文没有重写：

- 画布去掉 `hit` / `tip`，`R.on_click` 和 `cabinet.HIT` 删除，`slot_machine.lua` 不再处理 `machine` 节点。
- 主窗口重排：第一行是靠右的「?」（`paytable`，带 `tip`），然后是画布、结果卡片、灾后提示、现金、居中的按钮行。结果卡片（带底色的 `row`）加 `visibleIf: msg has`，`msg` 为 0 时整块收起；`r_idle` 删除。
- 现金那一行从官方数据源 `money` 换成 `win.cash`。`slots/spin.lua` 多了 `concealed`（两个相同当场退回、但等停稳才显示的那 50）和 `S.concealed()`，`S.finish()` 会清掉它；`slot_machine.lua` 在打开、点摇奖、领奖时写 `cash`，`slots/reels.lua` 在结果出来时写 `cash`。
- 文案全部重写：`data/slots_texts.json` 两条飘字，卡片的 `r_triple`…`r_paid`，两个弹窗的标题和句子。
- 测试：`env.lua` 去掉 `click_cell`；检查模块改名为 `window_check.py`（并入弹窗、文案块、背景图和 `nodes` / `find`）。Lua 399 条断言。

