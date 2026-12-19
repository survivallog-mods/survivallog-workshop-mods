# 挑战契约 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 做出《生存日志》官方格式 Lua 脚本 Mod「挑战契约」：新档开局立一条契约，每天结算守约奖励和破戒惩罚，上限随结算涨落，可以毁约。

**Architecture:** Mod 本体在 `mods/challenge_pact/`（`mod.json` + `data/` + `scripts/`）。脚本分两层：纯逻辑模块（数值表、契约判定、账本、上限分档、状态机）只通过全局接口表（`store`、`attr`、`buff` 等）碰游戏，能在借来的 Lua 5.2 里用替身做单元测试；接线模块（结算执行、窗口、小部件、入口）负责调接口。入口 `main.lua` 只做加载阶段的恢复和事件分发。

**Tech Stack:** 官方 Mod 格式 `format 23` / `api 7`，Lua 5.2。测试用 `uv run --no-project --with lupa`（借 Lua 5.2）和 `--with jsonschema`。官方校验用仓里的 `tools/validate.ps1`。

**Spec:** `docs/challenge_pact/superpowers/specs/2026-12-18-challenge-pact-design.md`（全部数值、契约清单、界面内容在这份里，下称「设计稿」）。配套 `docs/challenge_pact/challenge-pact-spec.md`、`docs/challenge_pact/challenge-pact-adr.md`。

> **2026-12-19 整体审查后改过的接口（以代码和台账的 `Final: fixed` 行为准，任务书里的草图没跟着改）：** 记录一律精确到分。`state.take_open()` 不带参数，只认新一轮信号；`state.detect_round(day, hour, minute, phase)`；`state.on_day_start(today)`；上限变动按笔记在 `state.apply_cap(id, kind, n)`，读档时 `state.migrate()`、`state.rollback(today, hour, minute)`；`ledger.truncate(day, hour, minute)`、`ledger.mark_break(day, hour, minute, done)`、`ledger.mark_midnight(day, hour, minute)`；小部件只写窗口里用到的路径；契约页日志只显示 10 行。

## Global Constraints

以下路径都相对仓库根 `E:\Game\Mod\survivallog-workshop-mods\`。

- 官方格式：`format: 23`、`api: 7`；只用官方接口，不绕过任何限制。`permissions` 不写。
- `id` 是 `com.local.survivallog.challenge_pact`，发布后不能改。条目 `key` 只用 `[a-z0-9_]`，1–48 位；脚本文件名只用小写字母、数字、`_`。
- JSON 必须严格：无注释、无尾逗号、UTF-8 无 BOM。一个文件坏了整个 Mod 不加载。
- Lua 5.2 方言：没有 `//` 和位运算，数都是双精度。禁用 `io`、`os`、`debug`、`package`、`load`。字符串长度按 UTF-16 计，不要用 `#` 或 `string.sub` 处理中文。
- 一次事件里 `buff.add` / `buff.remove` / `buff.extend` 合计最多 3 次。`attr.add` 每次 5 回、单次 ±50（生命 −20~+50）、每属性每日累计 200。`hint.show` 每次 3 条，`inv.add` 每次 20 回。
- 加载阶段（`main.lua` 顶层）只能调读接口、`store.*`、`event.on`、`time.after`、打开小部件。其它写接口放到事件里。
- 数据文件只有 `data/` 这一层会被读，文件名随意。每个 Mod 最多 100 条 Buff、200 件物品、32 个窗口；`scripts/` 最多 64 个文件。
- 每个 Lua 模块不超过 300 行。
- 数值一律照设计稿：档位天数、难度倍率、补剂和扣属性的矩阵、上限、庇佑和反噬的百分比。
- 不提交、不上传创意工坊，除非用户明确要求。用户要求提交时，信息格式是 `<type>：<描述>`，`type` 取 `feat` / `fix` / `refactor` / `test` / `docs` / `chore`。
- 跑官方校验前游戏必须关着、Steam 开着；往游戏目录拷文件前也一样。
- 这个仓里 `mods/collegegirl_*`、`tools/*.py` 有别人没提交的改动，不要碰。

## Review Focus

设计稿隐含、但没有哪个任务的测试直接覆盖、最容易伤到玩家的五种情况。每条都挂到了负责的那个任务的测试上：

1. 翻回前几天落在 0 点：当天的破戒要作废，前一天的奖励被存档退回去了要补发。→ Task 9。
2. 事件延后或丢失（队列满）：昨天的结算没做，下一个整点要能补上，补的时候不能重复发。→ Task 9。
3. 从灾变重启不发新一轮信号：要认出来是新回合并弹立约页。→ Task 6、Task 13。
4. 背包满了补剂放不下：要掉在脚边，不能白丢。→ Task 8。
5. 属性本来就低于 30 时破戒：不能把当前数值扣到 30 以下，也不能报错。→ Task 8。

## 文件结构

| 文件 | 职责 |
|---|---|
| `mods/challenge_pact/mod.json` | 身份 |
| `mods/challenge_pact/data/pact_core.json` | 守约干粮、清心茶、契约勋章 3 件；庇佑 5 档、反噬 5 档、烙印 2 段、清心茶和勋章的 Buff；配方 3 条；飘字 `texts` |
| `mods/challenge_pact/data/pact_tonics.json` | 契约补剂 20 个变体，生成物 |
| `mods/challenge_pact/data/pact_caps.json` | 上限特质 45 条，生成物 |
| `mods/challenge_pact/data/pact_windows.json` | 立约页、契约页、毁约确认页、小部件 |
| `mods/challenge_pact/scripts/main.lua` | 入口：加载阶段恢复、订阅事件、分发 |
| `scripts/pact/tables.lua` | 数值表和取整 |
| `scripts/pact/contracts.lua` | 15 条契约的逻辑数据和官方编号清单 |
| `scripts/pact/meat_dishes.lua` | 含肉含鱼的菜的编号清单，生成物 |
| `scripts/pact/judge.lua` | 把事件翻译成「违规 / 履约」的纯函数 |
| `scripts/pact/ledger.lua` | 每日账本：定性、连续天数、截断 |
| `scripts/pact/caps.lua` | 上限的分档方案和同步 |
| `scripts/pact/state.lua` | 契约状态机、新一轮识别、日志 |
| `scripts/pact/settlement.lua` | 结算执行：发奖、惩罚、毁约、对齐 |
| `scripts/pact/quickref.lua` | 忌口速查表的数据 |
| `scripts/pact/windows.lua` | 三个窗口的 `on_ui` |
| `scripts/pact/widget.lua` | 小部件的取值和刷新 |
| `scripts/pact/diag.lua` | 诊断打印，实测用，发布前关掉 |
| `tools/pact_gen_data.py` | 生成 `pact_tonics.json` 和 `pact_caps.json` |
| `tools/pact_gen_meat_dishes.py` | 生成 `meat_dishes.lua` |
| `tests/challenge_pact/run.py` | 测试运行器 |
| `tests/challenge_pact/sandbox.lua` | 游戏接口的替身 |
| `tests/challenge_pact/test_*.lua`、`test_*.py` | 单元测试和数据检查 |
| `docs/challenge_pact/manual-checks.md` | 进游戏实测的清单 |

存储键只有三个：`pact_state`（契约、状态、上限目标、进阶奖、日志）、`pact_ledger`（每天的定性）、`pact_settled_day`（计数器，镜像「结算到哪天」，随存档回退）。个人纪录用 `profile` 的 `best_<契约 key>`。

---

### Task 1: 测试运行器与替身沙盒

**Files:**
- Create: `tests/challenge_pact/run.py`
- Create: `tests/challenge_pact/sandbox.lua`
- Create: `tests/challenge_pact/fixtures/bad_slash.lua`（内容一行：`local x = 7 // 2`）
- Create: `tests/challenge_pact/fixtures/bad_os.lua`（内容一行：`return os.clock()`）
- Test: `tests/challenge_pact/test_sandbox.lua`

**Interfaces:**
- Produces（沙盒提供的全局，后面的测试都用）：
  - `reset()`：所有替身回到初始值。每个测试开头调。
  - `fire(name, e)`：按注册顺序调 `event.on(name, fn)` 登记的处理函数。每次调用先把「本次事件的 Buff 加删次数」清零，超过 3 次报错 `buff limit 3`。
  - `stub`：替身的可改状态。`stub.attrs[维]` 当前值（初始 80）、`stub.caps[维]` 上限（初始 100）、`stub.day` / `stub.hour` / `stub.phase`（初始 0 / 0 / `"pre"`）、`stub.sleeping`、`stub.wave`、`stub.bag`（`{ { item = , count = } }`）、`stub.bag_space`（初始 99）、`stub.buffs`、`stub.items[引用] = { kind = , sub = }`、`stub.handles[家具编号] = { 句柄, … }`、`stub.storage[句柄] = { { item = , count = } }`、`stub.random`（`math.random` 依次返回的序列，用完后返回 1）、`stub.ui_open` / `stub.ui_set` / `stub.ui_closed` / `stub.hints`（记录数组）。
  - `called(fn)`：本次 `reset()` 之后某接口的调用数组，每项是参数数组。例如 `called("attr.add")[1]` 是 `{ 句柄, "morale", -10 }`。
  - `eq(a, b, msg)`、`deep(a, b, msg)`：不等就 `error(msg, 2)`。
- 替身行为：`attr.add` 把值夹在 `[0, 上限]` 内。`inv.add` 往 `stub.bag` 里放，背包放不下时返回实际放入的件数，`options.drop` 为真时视为全给。`buff.add` / `remove` 维护 `stub.buffs[key]`。`store`、`profile`、`counter`、`tag` 用 Lua 表，存取都给拷贝。`furniture.count(id)` 在 `stub.handles[id]` 不存在时返回 0。`ui.open` / `ui.set` / `ui.close` 只记录；`ui.open` 每项是 `{ 窗口, 数据 }`。
- `require(name)`：`fixtures.*` 读 `tests/challenge_pact/fixtures/`，其余读 `mods/challenge_pact/scripts/`，把点换成路径分隔符。同一环境只加载一次。
- 沙盒里 `io`、`os`、`debug`、`package`、`load`、`loadfile`、`dofile`、`string.dump` 是 `nil`，`collectgarbage` 是空函数。

- [ ] **Step 1: 写失败的测试** `tests/challenge_pact/test_sandbox.lua`

```lua
reset()
eq(1 / 2, 0.5, "数字是双精度")
eq(io, nil, "没有 io"); eq(os, nil, "没有 os"); eq(load, nil, "没有 load")
eq(attr.get(actor.player(), "morale"), 80, "读接口")
attr.add(actor.player(), "morale", -999)
eq(stub.attrs.morale, 0, "夹在 0")
local ok = pcall(require, "fixtures.bad_slash")
eq(ok, false, "// 必须加载失败")
ok = pcall(require, "fixtures.bad_os")
eq(ok, false, "os 必须是 nil")
event.on("day_start", function(e)
  for i = 1, 4 do buff.add(actor.player(), "buff:x" .. i) end
end)
ok = pcall(fire, "day_start", { day = 2 })
eq(ok, false, "一次事件 4 次 buff.add 必须报错")
```

- [ ] **Step 2: 跑一遍确认失败**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `FAIL test_sandbox.lua`，原因是没有 `reset`。

- [ ] **Step 3: 实现运行器和沙盒**

`run.py`：用 `lupa.lua52.LuaRuntime`，按文件名顺序对每个 `test_*.lua` 新建一个运行时，先跑 `sandbox.lua` 再跑测试文件。每个文件打印 `PASS <文件> (N assertions)` 或 `FAIL <文件>: <错误>`，最后打印 `X passed, Y failed`，有失败退出码 1。把两个目录的绝对路径通过全局变量交给沙盒去读文件；读文件的能力只在沙盒启动时用，之后删掉。

`sandbox.lua` 按 Interfaces 写。读接口的替身：`actor.player()` 返回 1；`item.info(ref)` 查 `stub.items`，没有返回 `nil, "not_found"`；`time.day()` / `hour()` / `phase()` 读 `stub.day` / `stub.hour` / `stub.phase`；`wave.get()` 返回 `stub.wave`；`actor.state()` 返回 `{ sleeping = stub.sleeping }`；`furniture.list(id)` 返回 `stub.handles[id]` 或空表；`furniture.items(h)` 返回 `stub.storage[h]`；`name.get()` 返回 `"<" .. tostring(ref) .. ">"`；`recipe.unlock` 只记录；`hint.show` / `hint.float` 记到 `stub.hints`。

- [ ] **Step 4: 跑到通过**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `PASS test_sandbox.lua` 和 `1 passed, 0 failed`

- [ ] **Step 5: 提交检查点**（按全局约束，用户要求时才提交）

---

### Task 2: 骨架、身份与数值表

**Files:**
- Create: `mods/challenge_pact/mod.json`
- Create: `mods/challenge_pact/scripts/main.lua`（本任务只写 `local M = {}; return M`）
- Create: `mods/challenge_pact/scripts/pact/tables.lua`
- Create: `tests/challenge_pact/check_schema.py`
- Test: `tests/challenge_pact/test_tables.lua`

**Interfaces:**
- Produces（`require("pact.tables")`）：

```lua
T.MULT = { [1] = 0.5, [2] = 1, [3] = 1.5, [4] = 2 }     -- 难度 1–4 的倍率
function T.tier_of(keep_streak)              --> 1..5
function T.break_tier_of(break_streak)       --> 1..5
function T.cap_gain(tier)                    --> 0 | 0 | 1 | 2 | 3
function T.cap_loss(break_tier, diff)        --> 整数，至少 1
function T.potion(tier, diff)                --> { morale = , stamina = , satiety = , vitality = }，数值为 0 的维度没有这个键
function T.tonic_key(tier, diff)             --> "item:pact_tonic_t<档>_d<难度>"
function T.attr_hit(break_tier, diff)        --> { morale = , stamina = , satiety = }，负数，都不低于 −50
function T.materials(tier, diff)             --> { common = , mid = }
function T.again_hit(diff)                   --> 2 | 3 | 5 | 6
function T.void_cap(diff)                    --> -6 | -10 | -16 | -20
function T.milestone(tier)                   --> nil | "ration" | "tea" | "medal"
function T.ward_key(tier)                    --> "buff:pact_ward_N"
function T.backlash_key(tier)                --> "buff:pact_backlash_N"
function T.half_up(x)                        --> 四舍五入，负数按绝对值进位
T.COMMON = { 20001, 20005, 20004, 20003 }    -- 纸片、木片、铁皮、废塑料
T.MID = { 20300, 20301, 20310, 20210 }       -- 门板修补材料、窗户修补材料、万能加固件、电器元件
```

- 中度的基数（其余难度乘 `MULT` 再 `half_up`）：守约连续天数 `{2, 5, 10, 20}` 是一到四档的上限，之后是五档；破戒连续天数截到 5。补剂基数按档位：`{5,5}`、`{10,10}`、`{10,10,10}`、`{15,15,15,5}`、`{15,15,15,10}`；扣属性基数：`{-10}`、`{-20,-10}`、`{-20,-20,-10}`、`{-30,-20,-20}`、`{-30,-30,-20}`；材料基数 `{0,0}`、`{2,0}`、`{2,1}`、`{3,2}`、`{4,3}`。`cap_loss` 基数 `{1,1,2,2,3}`，`cap_gain` 基数 `{0,0,1,2,3}`（不乘倍率），再犯基数 3，毁约上限是 −5 乘倍率取整再翻倍。

- [ ] **Step 1: 写失败的测试** `tests/challenge_pact/test_tables.lua`

```lua
local T = require("pact.tables")
local function seq(f, t, want, msg)
  local got = {}
  for i = 1, #t do got[i] = f(t[i]) end
  deep(got, want, msg)
end
local function flat(f, diff, dims, want, msg)
  local got = {}
  for tier = 1, 5 do
    local r = f(tier, diff)
    for d = 1, #dims do
      if r[dims[d]] then got[#got + 1] = r[dims[d]] end
    end
  end
  deep(got, want, msg)
end

seq(T.tier_of, {0, 1, 2, 3, 5, 6, 10, 11, 20, 21, 99}, {1, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5}, "守约档位")
seq(T.break_tier_of, {0, 1, 2, 3, 4, 5, 9}, {1, 1, 2, 3, 4, 5, 5}, "破戒档位")
seq(T.cap_gain, {1, 2, 3, 4, 5}, {0, 0, 1, 2, 3}, "上限成长")
seq(T.again_hit, {1, 2, 3, 4}, {2, 3, 5, 6}, "再犯")
seq(T.void_cap, {1, 2, 3, 4}, {-6, -10, -16, -20}, "毁约上限")
eq(T.milestone(1), nil); eq(T.milestone(2), "ration"); eq(T.milestone(3), nil)
eq(T.milestone(4), "tea"); eq(T.milestone(5), "medal")
eq(T.half_up(2.5), 3); eq(T.half_up(-2.5), -3); eq(T.half_up(1.5), 2); eq(T.half_up(1.4), 1)
eq(T.ward_key(3), "buff:pact_ward_3"); eq(T.backlash_key(5), "buff:pact_backlash_5")
eq(T.tonic_key(3, 2), "item:pact_tonic_t3_d2")

local pd = { "morale", "stamina", "satiety", "vitality" }
flat(T.potion, 1, pd, {3,3, 5,5, 5,5,5, 8,8,8,3, 8,8,8,5}, "补剂 轻度")
flat(T.potion, 2, pd, {5,5, 10,10, 10,10,10, 15,15,15,5, 15,15,15,10}, "补剂 中度")
flat(T.potion, 3, pd, {8,8, 15,15, 15,15,15, 23,23,23,8, 23,23,23,15}, "补剂 重度")
flat(T.potion, 4, pd, {10,10, 20,20, 20,20,20, 30,30,30,10, 30,30,30,20}, "补剂 极重")
eq(T.potion(1, 2).satiety, nil, "一档没有饱腹"); eq(T.potion(3, 2).vitality, nil, "三档没有生命")

local hd = { "morale", "stamina", "satiety" }
flat(T.attr_hit, 1, hd, {-5, -10,-5, -10,-10,-5, -15,-10,-10, -15,-15,-10}, "扣属性 轻度")
flat(T.attr_hit, 2, hd, {-10, -20,-10, -20,-20,-10, -30,-20,-20, -30,-30,-20}, "扣属性 中度")
flat(T.attr_hit, 3, hd, {-15, -30,-15, -30,-30,-15, -45,-30,-30, -45,-45,-30}, "扣属性 重度")
flat(T.attr_hit, 4, hd, {-20, -40,-20, -40,-40,-20, -50,-40,-40, -50,-50,-40}, "扣属性 极重，单次不低于 −50")

for diff = 1, 4 do
  seq(function(t) return T.cap_loss(t, diff) end, {1, 2, 3, 4, 5},
      ({ [1] = {1,1,1,1,2}, [2] = {1,1,2,2,3}, [3] = {2,2,3,3,5}, [4] = {2,2,4,4,6} })[diff], "上限扣减")
  local m = {}
  for t = 1, 5 do m[t] = T.materials(t, diff).common .. "," .. T.materials(t, diff).mid end
  deep(m, ({ [1] = {"0,0","1,0","1,1","2,1","2,2"}, [2] = {"0,0","2,0","2,1","3,2","4,3"},
            [3] = {"0,0","3,0","3,2","5,3","6,5"}, [4] = {"0,0","4,0","4,2","6,4","8,6"} })[diff], "材料")
end
```

- [ ] **Step 2: 跑一遍确认失败**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `FAIL test_tables.lua`，`module 'pact.tables' not found`

- [ ] **Step 3: 写 `mod.json`、`main.lua`、`tables.lua`**

`mod.json` 原样：

```json
{
  "format": 23,
  "api": 7,
  "id": "com.local.survivallog.challenge_pact",
  "version": "0.1.0",
  "name": { "zh": "挑战契约", "en": "Challenge Pacts" },
  "author": "Night",
  "description": {
    "zh": "开局立一条契约，脚本每天盯着有没有破戒。守约给补剂、材料和属性上限；破戒扣心态、精力、饱腹并降低属性上限；可以毁约。含脚本：会改主角属性、加删本 Mod 的 Buff、往背包放本 Mod 的道具和官方材料、解锁本 Mod 的配方。玩家自制，与游戏官方无关。",
    "en": "Sign a pact at the start and the script watches for breaches. Keeping it grants a tonic, materials and higher stat caps; breaking it drains morale, stamina and satiety and lowers stat caps. You can break the pact. Contains scripts: it changes the protagonist's stats, adds and removes this mod's buffs, places this mod's items and official materials in the bag, and unlocks this mod's recipes. Fan-made, not affiliated with the game's developers."
  },
  "tags": ["Difficulty"]
}
```

- [ ] **Step 4: 跑到通过**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `2 passed, 0 failed`

- [ ] **Step 5: 写 `check_schema.py` 并跑通**

`check_schema.py`：用 `jsonschema.Draft7Validator`，把 `mods/challenge_pact/mod.json` 对 `_Guide/schema/mod.schema.json`、`mods/challenge_pact/data/*.json` 逐个对 `_Guide/schema/content.schema.json` 校验。全过打印 `SCHEMA_OK <文件数>`，有问题逐条打印 `路径: 原因` 并退出码 1。`_Guide` 在 `E:\SteamLibrary\steamapps\common\Survival Log\Mods\_Guide`。

Run: `uv run --no-project --with jsonschema python tests/challenge_pact/check_schema.py`
Expected: `SCHEMA_OK 1`

- [ ] **Step 6: 官方校验**

Run: `powershell -NoProfile -ExecutionPolicy Bypass -File tools\validate.ps1 -ModFolder challenge_pact`
Expected: 输出 `VALIDATE_EXIT=0`。然后看 `E:\SteamLibrary\steamapps\common\Survival Log\Mods\mod_report.txt` 里本 Mod：`Status` 是 `loaded`，`Script syntax` 一行是 `0 error(s)`，没有 `Problems` 一节。

- [ ] **Step 7: 提交检查点**

---

### Task 3: 契约表与判定

**Files:**
- Create: `mods/challenge_pact/scripts/pact/contracts.lua`
- Create: `mods/challenge_pact/scripts/pact/meat_dishes.lua`（生成物）
- Create: `tools/pact_gen_meat_dishes.py`
- Create: `mods/challenge_pact/scripts/pact/judge.lua`
- Test: `tests/challenge_pact/test_judge.lua`

**Interfaces:**
- Produces（`require("pact.contracts")`）：

```lua
C.ORDER = { "vegetarian", "boozer", "teetotal", "nosnack", "carnivore",
            "nocraft", "nocook", "nogarden", "nodefense",
            "goout", "stayhome", "earlybird",
            "nomed", "nomidnight", "selfsufficient" }   -- 选择框的顺序
C.CATEGORY[key]  --> "diet" | "hand" | "trip" | "discipline"
C.DIFF[key]      --> 1..4
C.MODE[key]      --> "instant" | "eod"    -- eod 只有 boozer、goout
function C.index(key) --> 1..15；function C.key(index) --> key
C.MEAT = { [2] = true, [4] = true }
C.DEFENSE = { 36002, 36003, …, 36030 }                 -- 29 个连续编号
C.DRINK_STATION = { [50004] = true, [50005] = true }   -- 榨汁机、咖啡机
C.HOME_STORAGE = { … }                                 -- 家里常见储物家具的官方编号
```

难度：`vegetarian` 2、`boozer` 2、`teetotal` 1、`nosnack` 1、`carnivore` 3、`nocraft` 3、`nocook` 3、`nogarden` 2、`nodefense` 4、`goout` 2、`stayhome` 4、`earlybird` 1、`nomed` 3、`nomidnight` 2、`selfsufficient` 3。分类：前五个 `diet`，接下来四个 `hand`，再三个 `trip`，最后三个 `discipline`。

`C.HOME_STORAGE` 从 `_Guide/Appendix_OfficialFurniture.md` 里挑名字是这些的全部编号：双开门冰箱、冰箱、冰柜、大容量冰柜、食堂冰箱、冷饮柜、豪华版双门冰箱、大储物柜、储物柜、普通储物柜、橱柜、金属柜、保险箱、大型置物架、中型置物架、小型置物架、超大型置物架、衣柜、床头柜、抽屉柜。

- Produces（`require("pact.judge")`，全是纯函数）：

```lua
function J.own(ref)                          --> 布尔，"item:pact_" 开头
function J.item_verdict(key, ref, info)      --> "banned" | "met" | nil
function J.craft_verdict(key)                --> "banned" | nil
function J.cook_verdict(key, furniture_id)   --> "banned" | nil
function J.plant_verdict(key)                --> "banned" | nil
function J.build_verdict(key, furniture_id)  --> "banned" | nil
function J.explore_verdict(key, hour)        --> "banned" | "met" | nil
function J.trade_verdict(key, event_name)    --> "banned" | nil   event_name 是 trade_done / order_done / neighbor_gift
function J.midnight_verdict(key, sleeping, wave_fighting)  --> "banned" | nil
function J.at_eod(key, fulfilled, waived)    --> "keep" | "pass" | "break"
function J.text_key(key, event_name)         --> 飘字 texts 的 key，见下
```

- 判定规则照设计稿的契约清单。`meat_dishes.lua` 是 `return { [编号] = true, … }`：`tools/pact_gen_meat_dishes.py` 读 `_Guide/data/OfficialCooking.json` 和 `OfficialItems.json`（字段名以文件为准），挑出「用料里有分类 2 或 4 的食材、而成品自己不是分类 2 或 4」的菜，把成品四个品质的编号都写进去，文件头注释写明生成日期和数据来源。
- `J.text_key`：素食主义者、肉食主义者、戒零食饮料 → `brk_eat`；戒酒 → `brk_drink`；不吃药 → `brk_med`；不做东西 → `brk_craft`；不下厨 → `brk_cook`；不种地 → `brk_plant`；不筑工事 → `brk_build`；足不出户 → `brk_explore`；日落而息 → `brk_night`；自给自足 → `brk_trade`；不熬夜 → `brk_awake`；每天出门日末没做到 → `brk_no_out`；嗜酒如命日末没做到 → `brk_no_drink`。

- [ ] **Step 1: 写失败的测试** `tests/challenge_pact/test_judge.lua`

```lua
local J = require("pact.judge")
local C = require("pact.contracts")
eq(#C.ORDER, 15); eq(C.key(C.index("carnivore")), "carnivore"); eq(C.DIFF.nodefense, 4)
eq(#C.DEFENSE, 29); eq(C.MODE.boozer, "eod"); eq(C.MODE.goout, "eod"); eq(C.MODE.vegetarian, "instant")

local meat = { kind = "food", sub = 2 }
local fish = { kind = "food", sub = 4 }
local rice = { kind = "food", sub = 1 }
eq(J.item_verdict("vegetarian", 2110, meat), "banned")
eq(J.item_verdict("vegetarian", 13836, rice), "banned", "午餐肉盖饭算肉")
eq(J.item_verdict("vegetarian", 2117, { kind = "food", sub = 3 }), nil, "蛋奶算素")
eq(J.item_verdict("carnivore", 2502, rice), "banned")
eq(J.item_verdict("carnivore", 2110, meat), nil)
eq(J.item_verdict("carnivore", 2110, fish), nil)
eq(J.item_verdict("nosnack", 2913, { kind = "food", sub = 9 }), "banned", "热水是软饮料")
eq(J.item_verdict("nosnack", 2101, rice), nil, "压缩饼干是主食")
eq(J.item_verdict("teetotal", 2158, { kind = "food", sub = 10 }), "banned")
eq(J.item_verdict("boozer", 2158, { kind = "food", sub = 10 }), "met")
eq(J.item_verdict("nomed", 2400, { kind = "medicine", sub = 0 }), "banned")
eq(J.item_verdict("nomed", "item:pact_tonic_t1_d2", { kind = "medicine", sub = 0 }), nil, "契约自己的道具")

eq(J.craft_verdict("nocraft"), "banned"); eq(J.craft_verdict("nocook"), nil)
eq(J.cook_verdict("nocook", 15001), "banned")
eq(J.cook_verdict("nocook", 50004), nil, "榨汁机不算下厨"); eq(J.cook_verdict("nocook", 50005), nil)
eq(J.plant_verdict("nogarden"), "banned")
eq(J.build_verdict("nodefense", 36027), "banned")
eq(J.build_verdict("nodefense", 30000), nil, "门不算防御装置")
eq(J.explore_verdict("stayhome", 10), "banned")
eq(J.explore_verdict("earlybird", 19), "banned"); eq(J.explore_verdict("earlybird", 18), nil)
eq(J.explore_verdict("goout", 10), "met")
for _, ev in ipairs({ "trade_done", "order_done", "neighbor_gift" }) do
  eq(J.trade_verdict("selfsufficient", ev), "banned")
end
eq(J.midnight_verdict("nomidnight", false, false), "banned")
eq(J.midnight_verdict("nomidnight", false, true), nil, "0 点在打尸潮顺延")
eq(J.midnight_verdict("nomidnight", true, false), nil)
eq(J.at_eod("goout", false, false), "break"); eq(J.at_eod("goout", false, true), "pass")
eq(J.at_eod("goout", true, false), "keep")
eq(J.own("item:pact_ration"), true); eq(J.own(2110), false)
eq(J.text_key("vegetarian", "item_used"), "brk_eat"); eq(J.text_key("goout", "eod"), "brk_no_out")
```

- [ ] **Step 2: 跑一遍确认失败**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `FAIL test_judge.lua`，`module 'pact.contracts' not found`

- [ ] **Step 3: 写生成脚本并生成 `meat_dishes.lua`**

Run: `python tools/pact_gen_meat_dishes.py`
Expected: 打印 `MEAT_DISHES <N>`，N 大于 0，生成的文件里有 `[13836] = true`。

- [ ] **Step 4: 实现 `contracts.lua` 和 `judge.lua`**

- [ ] **Step 5: 跑到通过**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `3 passed, 0 failed`

- [ ] **Step 6: 提交检查点**

---

### Task 4: 每日账本

**Files:**
- Create: `mods/challenge_pact/scripts/pact/ledger.lua`
- Test: `tests/challenge_pact/test_ledger.lua`

**Interfaces:**
- Consumes：`store.*`、`counter.*`。
- Produces（`require("pact.ledger")`）：

```lua
function L.reset()                                  -- 清空账本
function L.get(day)                                 --> nil | { v = "keep"|"break"|"pass", h = 小时 }
function L.mark(day, v, hour)
function L.mark_break(day, hour)                    --> true 今天第一次破戒；false 今天已经破戒
function L.set_met(day, hour) / L.met(day)          -- 义务型今天完成了
function L.wave_sample(day, fighting, skipped)      -- 每个整点记一次
function L.all_day_wave(day)                        --> 当天 24 个整点都在交战、且没有被合并过
function L.last_judged()                            --> 整数或 nil
function L.streaks()                                --> { keep = n, brk = n }
function L.truncate(day, hour)                      --> 删掉比现在晚的记录，返回删了几条
function L.mark_skipped(from_day, to_day)           -- 这几天全记 pass
function L.marker() / L.set_marker(day)             -- 计数器 pact_settled_day
```

- 存储键 `pact_ledger`：`{ days = { [天] = { v = , h = } }, met = { [天] = 小时 }, wave = { [天] = { f = 交战整点数, n = 总整点数, skip = 布尔 } } }`。`pass` 日不打断连续天数。
- `truncate`：天数比现在大的一律删；天数相等的，定性记录和完成标记的小时数比现在大的删。

- [ ] **Step 1: 写失败的测试** `tests/challenge_pact/test_ledger.lua`

```lua
local L = require("pact.ledger")

reset()
for d = 1, 3 do L.mark(d, "keep", 0) end
deep(L.streaks(), { keep = 3, brk = 0 }, "连续守约 3 天")
L.mark(4, "break", 13)
deep(L.streaks(), { keep = 0, brk = 1 }, "破戒清零守约")
L.mark(5, "keep", 0); L.mark(6, "pass", 0); L.mark(7, "keep", 0)
deep(L.streaks(), { keep = 2, brk = 0 }, "顺延不打断")
eq(L.last_judged(), 7)

reset()
eq(L.mark_break(10, 13), true, "第一次"); eq(L.mark_break(10, 20), false, "同一天再犯")
L.mark_break(11, 9)
deep(L.streaks(), { keep = 0, brk = 2 }, "连续破戒 2 天")

reset()
L.mark_break(10, 13); L.set_met(11, 8)
eq(L.truncate(10, 0), 2, "回到第 10 天 0 点：当天的破戒和之后的完成标记都作废")
eq(L.get(10), nil); eq(L.met(11), nil)
reset(); L.mark_break(10, 13)
eq(L.truncate(10, 15), 0, "平常读档不洗掉今天的破戒"); eq(L.get(10).v, "break")

reset()
for h = 0, 23 do L.wave_sample(12, true, 0) end
eq(L.all_day_wave(12), true, "整天都在打尸潮")
reset()
for h = 0, 22 do L.wave_sample(12, true, 0) end
eq(L.all_day_wave(12), false, "差一个小时不算整天")
reset()
for h = 0, 23 do L.wave_sample(12, true, 0) end
L.wave_sample(12, true, 1)
eq(L.all_day_wave(12), false, "整点被合并过就不算")

reset()
for d = 1, 200 do L.mark(d, "keep", 0) end
eq(L.streaks().keep, 200, "长档的连续天数")

reset()
L.mark(9, "keep", 0); L.set_marker(9)
eq(L.marker(), 9)
```

- [ ] **Step 2: 跑一遍确认失败**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `FAIL test_ledger.lua`，`module 'pact.ledger' not found`

- [ ] **Step 3: 实现 `ledger.lua`**

- [ ] **Step 4: 跑到通过**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `4 passed, 0 failed`

- [ ] **Step 5: 提交检查点**

---

### Task 5: 上限分档

**Files:**
- Create: `mods/challenge_pact/scripts/pact/caps.lua`
- Test: `tests/challenge_pact/test_caps.lua`

**Interfaces:**
- Produces（`require("pact.caps")`，除 `read_live`、`sync` 外都是纯函数）：

```lua
S.FLOOR = 50
S.UP_DENOMS = { 1, 2, 4, 8, 15, 15, … }     -- 4 个零头加 30 个 15，共 34 个
S.DOWN_DENOMS = { 1, 2, 4, 8, 16, 20, 20, 20, 20, 20, 20 }  -- 11 个
function S.key_up(i)          --> "buff:pact_cap_up_01" … "buff:pact_cap_up_34"
function S.key_down(i)        --> "buff:pact_cap_down_1" … "buff:pact_cap_down_11"
function S.decompose(denoms, n)   --> { true 的下标集合 }，从大面额往下贪心
function S.plan(up_now, down_now, up_target, down_target)
      --> { { op = "add" | "remove", key = "buff:…" }, … }   先删后加
function S.first(ops, n)      --> 前 n 个
function S.reward(cap, gain)  --> 新的 { up = , down = }
function S.penalty(cap, loss, caps_now)   --> 新的 { up = , down = }
function S.voided(cap, depth, caps_now)   --> 新的 { up = , down = }
function S.read_live()        --> 读接口：身上的 { up = 集合, down = 集合 }
function S.sync(budget, cap) --> 写接口：把身上挂着的特质对齐到 cap = { up = , down = }，最多做 budget 次 buff 加删，返回实际做了几次
```

- `cap` 是 `{ up = n, down = n }`：涨的时候四项上限各加 `up`，扣的时候饱腹、心态、精力各减 `down`，两者不同时大于 0。
- 奖励先抵扣 `down`，多余的才进 `up`。惩罚先抵扣 `up`，多余的才进 `down`。`down` 最多加到三项上限里最低的那项离 50 还差多少（`caps_now` 是这三项的当前上限）。毁约：`up` 清零，`down` 至少是 `depth`，同样受 50 这条线限制。
- `sync` 每次调用都重新 `buff.has` 一遍 45 个特质，算出差额再做，所以事件丢了下次自然会补上。调用方保证 `budget` 不超过 3 减去本次事件已经用掉的次数。

- [ ] **Step 1: 写失败的测试** `tests/challenge_pact/test_caps.lua`

```lua
local S = require("pact.caps")
eq(#S.UP_DENOMS, 34); eq(#S.DOWN_DENOMS, 11)
eq(S.key_up(1), "buff:pact_cap_up_01"); eq(S.key_up(34), "buff:pact_cap_up_34")
eq(S.key_down(11), "buff:pact_cap_down_11")

local function total(denoms, set)
  local n = 0
  for i in pairs(set) do n = n + denoms[i] end
  return n
end
for _, n in ipairs({ 0, 1, 2, 3, 7, 14, 15, 16, 18, 19, 464 }) do
  eq(total(S.UP_DENOMS, S.decompose(S.UP_DENOMS, n)), n, "正向凑出 " .. n)
end
eq(total(S.DOWN_DENOMS, S.decompose(S.DOWN_DENOMS, 88)), 88, "负向凑出 88")

local function nops(a, b, c, d) return #S.plan(a, b, c, d) end
eq(nops(S.decompose(S.UP_DENOMS, 15), {}, S.decompose(S.UP_DENOMS, 16), {}), 1, "15 到 16 只加一个")
eq(nops(S.decompose(S.UP_DENOMS, 18), {}, S.decompose(S.UP_DENOMS, 19), {}), 3, "18 到 19 要三步")
eq(nops(S.decompose(S.UP_DENOMS, 14), {}, S.decompose(S.UP_DENOMS, 15), {}), 4, "14 到 15 要四步")
eq(#S.first(S.plan(S.decompose(S.UP_DENOMS, 14), {}, S.decompose(S.UP_DENOMS, 15), {}), 3), 3, "分步做")

deep(S.reward({ up = 0, down = 2 }, 3), { up = 1, down = 0 }, "先抵扣")
deep(S.reward({ up = 5, down = 0 }, 2), { up = 7, down = 0 })
deep(S.penalty({ up = 5, down = 0 }, 3, { satiety = 100, morale = 100, stamina = 100 }), { up = 2, down = 0 })
deep(S.penalty({ up = 0, down = 0 }, 60, { satiety = 100, morale = 100, stamina = 100 }), { up = 0, down = 50 }, "最低到 50")
deep(S.penalty({ up = 0, down = 0 }, 60, { satiety = 120, morale = 100, stamina = 90 }), { up = 0, down = 40 }, "按最低的一项")
deep(S.penalty({ up = 0, down = 0 }, 60, { satiety = 50, morale = 60, stamina = 70 }), { up = 0, down = 0 }, "已经到线")
deep(S.voided({ up = 30, down = 0 }, 10, { satiety = 100, morale = 100, stamina = 100 }), { up = 0, down = 10 })
deep(S.voided({ up = 0, down = 0 }, 10, { satiety = 55, morale = 60, stamina = 70 }), { up = 0, down = 5 })

reset()
buff.add(actor.player(), S.key_up(34))         -- 身上只有一个 15
local live = S.read_live()
eq(live.up[34], true, "读出身上挂着的")
eq(S.sync(3, { up = 16, down = 0 }), 1, "补上一个 1")
eq(buff.has(actor.player(), S.key_up(1)), true)
eq(#called("buff.add") + #called("buff.remove"), 2, "测试里加的那一次加同步补的那一次")
eq(S.sync(3, { up = 16, down = 0 }), 0, "已经对齐就什么都不做")
```

- [ ] **Step 2: 跑一遍确认失败**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `FAIL test_caps.lua`，`module 'pact.caps' not found`

- [ ] **Step 3: 实现 `caps.lua`**

- [ ] **Step 4: 跑到通过**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `5 passed, 0 failed`

- [ ] **Step 5: 提交检查点**

---

### Task 6: 契约状态机

**Files:**
- Create: `mods/challenge_pact/scripts/pact/state.lua`
- Test: `tests/challenge_pact/test_state.lua`

**Interfaces:**
- Consumes：`ledger.reset`。
- Produces（`require("pact.state")`）：

```lua
function St.get()                     --> nil | { contract = , st = , void_day = , cap = { up = , down = } , unlocked = {…} , log = {…} }
function St.sign(key)                 --> true | false   没立约或窗口期才能立
function St.in_window()               --> 布尔：没立约，或 st == "window"
function St.is_active()
function St.on_day_start()            --> 窗口期的契约在这一刻生效
function St.void(day)                 --> true | false   只有生效中能毁约
function St.drop()                    --> 窗口期放弃：回到没立约
function St.push_log(kind, day, n, item)   -- kind 取 keep / break / tier / unlock / void / sign / pass，最多留 20 条，新的在前
function St.reset_round()             --> 只清 store 里的东西；计数器留给调用方在事件里清
function St.detect_round(day, phase)  --> 是新一轮就 reset_round 并返回 true
function St.request_open() / St.take_open(day, phase) / St.set_prompted()
```

- 存储键 `pact_state`：`{ contract = , st = "window" | "active" | "voided", void_day = , cap = { up = , down = }, unlocked = { ration = , tea = , medal = }, open = 布尔, prompted = 布尔, log = { … } }`。`get()` 返回拷贝。
- `detect_round`：有生效或已毁约的契约，并且（`phase == "pre"`，或 `day <= 1`），就是新一轮。识别出来后顺手 `request_open()`。
- `take_open`：`open` 为真，或者（没立约、没提示过、`phase == "pre"` 或 `day <= 1`）时返回真，并把 `prompted` 和 `open` 清掉。
- `on_day_start` 只在 `st == "window"` 时把它改成 `active`。

- [ ] **Step 1: 写失败的测试** `tests/challenge_pact/test_state.lua`

```lua
local St = require("pact.state")

reset()
eq(St.sign("vegetarian"), true); eq(St.get().st, "window")
eq(St.sign("nocraft"), true, "窗口期可以换"); eq(St.get().contract, "nocraft")
eq(St.drop(), true); eq(St.get(), nil, "窗口期可以放弃")
St.sign("vegetarian"); St.on_day_start()
eq(St.get().st, "active"); eq(St.in_window(), false)
eq(St.sign("nocook"), false, "生效后不能换"); eq(St.drop(), false)
eq(St.void(5), true); eq(St.get().st, "voided"); eq(St.get().void_day, 5)
eq(St.void(6), false, "只能毁约一次")

reset()
eq(St.detect_round(5, "post"), false, "没立约不算新一轮")
St.sign("goout"); St.on_day_start()
eq(St.detect_round(5, "post"), false, "正常的读档")
eq(St.detect_round(1, "post"), true, "从灾变重启"); eq(St.get(), nil, "清空了")
reset()
St.sign("goout"); St.on_day_start()
eq(St.detect_round(0, "pre"), true, "回到灾前"); eq(St.get(), nil)

reset()
eq(St.take_open(0, "pre"), true, "新档第一次进局")
eq(St.take_open(0, "pre"), false, "提示过就不再弹")
reset()
eq(St.take_open(30, "post"), false, "过了开局的旧档不弹")
St.request_open()
eq(St.take_open(30, "post"), true, "新一轮的信号来了就弹"); eq(St.take_open(30, "post"), false)
reset()
St.set_prompted()
eq(St.take_open(0, "pre"), false, "选了暂不立约就不再弹")

reset()
for i = 1, 25 do St.push_log("keep", i, 1) end
eq(#St.get().log, 20, "只留 20 条"); eq(St.get().log[1].d, 25, "新的在前")
```

- [ ] **Step 2: 跑一遍确认失败**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `FAIL test_state.lua`，`module 'pact.state' not found`

- [ ] **Step 3: 实现 `state.lua`**

- [ ] **Step 4: 跑到通过**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `6 passed, 0 failed`

- [ ] **Step 5: 提交检查点**

---

### Task 7: 数据——物品、Buff、配方、飘字

**Files:**
- Create: `mods/challenge_pact/data/pact_core.json`
- Create: `tools/pact_gen_data.py`，运行后生成 `mods/challenge_pact/data/pact_tonics.json` 和 `pact_caps.json`
- Modify: `tests/challenge_pact/run.py`（把数据文件的内容交给沙盒）、`tests/challenge_pact/sandbox.lua`（加 `DATA`）
- Test: `tests/challenge_pact/test_data.py`、`tests/challenge_pact/test_items.lua`

**Interfaces:**
- Consumes：`tables.ward_key` / `backlash_key` / `potion` / `tonic_key` 的键名和数值，`caps` 的特质键名和面额。
- Produces：Task 8 用这些物品、Buff、配方、飘字键。沙盒新全局 `DATA.get(块名, 引用)`：块名取 `items` / `buffs` / `recipes` / `texts` / `windows`，引用写 `"item:pact_ration"` 或 `"buff:pact_ward_1"` 这样，返回那条数据的 Lua 表；`run.py` 把 `data/*.json` 里同名的块合并后交给沙盒。

物品（`appearanceOf` 必须是白名单附录第 9 节里同类的官方物品）：

| key | kind | 关键字段 |
|---|---|---|
| `pact_tonic_t<档>_d<难度>`，共 20 个 | medicine | `appearanceOf` 2413，`useTimes` 1，`shelfLifeDays` 5，`food` 等于 `tables.potion(档, 难度)`，没有的维度不写。名字「契约补剂（三档·中度）」，描述里写明每个维度的数字，中英各一份。不写 `script` |
| `pact_ration` | food，`subCategory` 1 | `appearanceOf` 2101，`food` `{ "satiety": 30, "morale": 5 }`，`shelfLifeDays` 60 |
| `pact_tea` | medicine | `appearanceOf` 2003，`useTimes` 1，`addBuffs` `["buff:pact_tea_buff"]` |
| `pact_medal` | medicine | `appearanceOf` 2411，`useTimes` 1，`addBuffs` `["buff:pact_medal_buff"]` |

Buff：

| key | 字段 |
|---|---|
| `pact_ward_1` … `pact_ward_5` | `durationSec` 259200，`rates`：一档 `consume.morale -0.1`；二档加 `consume.stamina -0.1`；三档两项都 −0.15、`moveSpeed 0.1`；四档两项都 −0.2、`moveSpeed 0.15`；五档两项都 −0.25、`moveSpeed 0.2`、`consume.satiety -0.1` |
| `pact_backlash_1` … `pact_backlash_5` | `durationSec` 86400，`rates`：一档 `gain.morale -0.3`；二档 −0.35、`consume.stamina 0.15`；三档 −0.4、`consume.stamina 0.15`、`moveSpeed -0.1`；四档 −0.5、`consume.stamina 0.2`、`moveSpeed -0.1`、`consume.satiety 0.1`；五档 −0.5、`consume.stamina 0.2`、`moveSpeed -0.15`、`consume.satiety 0.15` |
| `pact_brand_1` | `durationSec` 259200，`rates` `gain.morale -0.6`、`consume.stamina 0.2`、`moveSpeed -0.3`、`consume.satiety 0.2`，`endBuffs` `["buff:pact_brand_2"]` |
| `pact_brand_2` | 同上，不写 `endBuffs` |
| `pact_tea_buff` | `durationSec` 43200，`rates` `consume.morale -0.3` |
| `pact_medal_buff` | `durationSec` 259200，`rates` `consume.morale -0.2`、`consume.stamina -0.2` |
| `pact_cap_up_01` … `_34` | `permanent: true`，`maxStats` 四项各 `UP_DENOMS[i]` |
| `pact_cap_down_1` … `_11` | `permanent: true`，`maxStats` 饱腹、心态、精力各 `−DOWN_DENOMS[i]`，不写生命 |

每条 Buff 都要有中英文名字和描述。

配方（都 `locked: true`）：`pact_ration_recipe` 材料 `[2101, 2101, 20001]`，产物 `["item:pact_ration"]`；`pact_tea_recipe` 材料 `[2169, 2169]`，产物 `["item:pact_tea"]`；`pact_medal_recipe` 材料 `[20004, 20104, 20001]`，产物 `["item:pact_medal"]`。

飘字 `texts`（中英各一句，填空位数两边一致）：Task 3 列的 13 个 `brk_*`。`brk_eat`、`brk_drink`、`brk_med` 是「破戒：吃了 / 喝了 / 用了 {0}（连续第 {1} 天破戒）」，其余 10 个 `brk_*` 只有一个填空放天数；`brk_again`「再犯：心态 −{0}」；`keep_day`「守约第 {0} 天，{1} 档。」；`tier_up`「进入 {0} 档，奖励升级。」；`unlock_ration`、`unlock_tea`、`unlock_medal` 各一句；`voided`「毁约。上限下降，毁约烙印持续 6 天，本局不能再立约。」

- [ ] **Step 1: 写失败的测试** `tests/challenge_pact/test_items.lua`

```lua
local T = require("pact.tables")
for tier = 1, 5 do
  for diff = 1, 4 do
    local it = DATA.get("items", T.tonic_key(tier, diff))
    eq(it ~= nil, true, "缺 " .. T.tonic_key(tier, diff))
    deep(it.food, T.potion(tier, diff), "补剂 " .. tier .. "/" .. diff)
    eq(it.useTimes, 1); eq(it.shelfLifeDays, 5); eq(it.appearanceOf, 2413)
    eq(type(it.name.zh), "string"); eq(type(it.name.en), "string")
    eq(type(it.desc.zh), "string"); eq(type(it.desc.en), "string")
  end
end
local r = DATA.get("items", "item:pact_ration")
deep(r.food, { satiety = 30, morale = 5 }); eq(r.subCategory, 1); eq(r.shelfLifeDays, 60)
deep(DATA.get("items", "item:pact_tea").addBuffs, { "buff:pact_tea_buff" })
deep(DATA.get("items", "item:pact_medal").addBuffs, { "buff:pact_medal_buff" })
eq(DATA.get("recipes", "recipe:pact_ration_recipe").locked, true)
```

- [ ] **Step 2: 写失败的测试** `tests/challenge_pact/test_data.py`

断言如下，一条不符就打印 `DATA_FAIL <原因>`，最后有失败退出码 1；全过打印 `DATA_OK`。

1. `mod.json`：`format == 23`、`api == 7`、`id == "com.local.survivallog.challenge_pact"`、`permissions` 不存在或等于 `[]`、`tags ⊆` 官方 7 个标签。
2. 物品的键恰好是 20 个 `pact_tonic_t<1–5>_d<1–4>` 加 `pact_ration`、`pact_tea`、`pact_medal`；上表每个字段逐一相等；没有一件写 `"tradable": true`；补剂的描述里带着它自己的每个数字。
3. Buff 的键恰好是 55 个：庇佑 5、反噬 5、烙印 2、茶和勋章 2、正向特质 34、负向特质 11。每条的 `durationSec`、`rates`、`endBuffs`、`maxStats`、`permanent` 和上表逐一相等（特质的面额按 Task 5 的两个面额表）。
4. 配方 3 条，都 `locked`，`materials`、`products` 和上表相等。
5. `texts`：每个 key 匹配 `^[a-z0-9_]{1,48}$`；中英文的 `{0}`–`{3}` 个数相等。用正则 `hint%.show%(\s*"([a-z0-9_]+)"` 和 `hint%.float%(` 同样的写法扫 `mods/challenge_pact/scripts/` 下所有 `.lua`，扫出来的键必须都在 `texts` 里（现在脚本里还没有飘字，这条先空着通过，Task 8 起才真正起作用）。
6. 数据里 `script` 字段指向的模块文件存在。

- [ ] **Step 3: 跑一遍确认失败**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `FAIL test_items.lua`，`DATA` 是 `nil`

Run: `uv run --no-project --with jsonschema python tests/challenge_pact/test_data.py`
Expected: `DATA_FAIL 找不到 mods/challenge_pact/data`

- [ ] **Step 4: 改 `run.py` 和沙盒，写 `pact_core.json`、`pact_gen_data.py`，生成两个数据文件**

`run.py` 用 Python 读 JSON，递归转成 Lua 表交给沙盒；沙盒把它们合并成 `DATA`，并提供 `DATA.get`。转换时空数组要转成空表，不要依赖 `#` 判断。

Run: `python tools/pact_gen_data.py`
Expected: 打印 `GEN_OK 45 buffs, 20 items`

- [ ] **Step 5: 跑到通过，再过 schema 和官方校验**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `7 passed, 0 failed`

Run: `uv run --no-project --with jsonschema python tests/challenge_pact/test_data.py`
Expected: `DATA_OK`

Run: `uv run --no-project --with jsonschema python tests/challenge_pact/check_schema.py`
Expected: `SCHEMA_OK 4`

Run: `powershell -NoProfile -ExecutionPolicy Bypass -File tools\validate.ps1 -ModFolder challenge_pact`
Expected: `VALIDATE_EXIT=0`，报告里本 Mod `loaded`、`Problems` 为 0。

- [ ] **Step 6: 提交检查点**

---

### Task 8: 每日结算与当场惩罚

**Files:**
- Create: `mods/challenge_pact/scripts/pact/settlement.lua`
- Test: `tests/challenge_pact/test_settlement.lua`

**Interfaces:**
- Consumes：`tables`、`ledger`、`caps`、`state` 的全部接口；`judge.at_eod`、`judge.text_key`。
- Produces（`require("pact.settlement")`）：

```lua
function S.on_violation(key, day, hour, text_key, item_ref)   -- 当场判定：第一次破戒吃整套惩罚，同一天再犯只扣心态
function S.on_met(key, day, hour)        -- 义务型今天完成了
function S.on_day_start(day)             -- 给前一天定性并结算；day == 1 且账本是空的只写标记
function S.reconcile(today, hour)        -- 每个整点和读档后第一次事件调：补结算、补查 0 点、对齐 Buff 和上限
function S.midnight_check(today)         -- 不熬夜的 0 点检查
function S.note_built(furniture_id) / S.poll_defense(today)   -- 防御装置：装好的记一笔，整点核对升级款
function S.void_now(day)
function S.flush_hints(hour)             -- 把攒着的结算飘字在 1 点发出去
```

- `S.begin_event()` 在每个游戏事件的开头调一次，把「本次事件已用掉的 Buff 加删次数」清零。入口每个处理函数的第一行调它；测试里直接调上面的接口时，每模拟一个事件调一次。

- **当场破戒**：`ledger.mark_break` 返回 false 就是再犯，只扣 `again_hit`。第一次：扣属性（只扣这张表里有的维度；每一维扣到 30 为止，已经不到 30 的不扣，也不调 `attr.add`）；摘掉庇佑、挂上本档反噬；上限目标按 `caps.penalty` 改，`caps_now` 现读 `attr.max`；记日志；飘字用 `text_key`，有物品的传 `name.get("item", ref)` 和连续天数。
- **日末结算**（契约生效中才做）：计数器标记已经等于今天就不做。前一天没有定性时：当场判定的契约记守约；日末判定的按 `judge.at_eod(key, ledger.met(前一天), ledger.all_day_wave(前一天))`。中间被跳过的日子全记顺延。守约日：补剂 `inv.add(tables.tonic_key(档, 难度), 1, { drop = true })`；材料从 `tables.COMMON` / `MID` 里用 `math.random` 抽，一件一次 `inv.add`；上限目标按 `caps.reward` 改；进了带进阶奖的档位且没解锁过就 `recipe.unlock("recipe:pact_<进阶奖>_recipe")`；进档时多一条 `tier_up` 飘字；个人纪录取大的写 `profile` 的 `best_<key>`。日末判定的破戒走和当场破戒一样的惩罚。最后写标记、记日志。
- **飘字**：结算时先把要发的存进模块变量，`flush_hints` 在 `hour >= 1` 才发，避开 0 点的每日结算页。
- **对齐**（`reconcile`）：契约生效中才做。标记小于今天 → 调 `on_day_start(today)` 补做。契约是不熬夜、现在是 0 点、今天还没有定性记录 → `midnight_check`。今天没破戒且守约连续至少 1 天 → 身上应该有本档庇佑、没有反噬；今天破戒了 → 没有庇佑、有本档反噬。差额用掉几次 `buff` 加删，剩下的额度（最多 3）交给 `caps.sync`。攒着飘字且 `hour >= 1` → 发出去。
- 补做结算时日志和进阶奖靠「已做过」去重：同一天同一种日志不重复记；`recipe.unlock` 对已解锁的配方再调一次没有副作用，但补做时必须再调，因为解锁记录会随存档退回。
- **毁约**：状态改成已毁约并记下日子；上限目标按 `caps.voided` 改；摘掉庇佑和反噬，挂上 `buff:pact_brand_1`；发 `voided` 飘字；记日志。
- **防御装置**：`note_built` 把这件的当前数量记进 `store` 的 `pact_state.seen[编号]`。`poll_defense` 对 `C.DEFENSE` 逐个 `furniture.count`，比记下的多就 `on_violation(key, …, "brk_build")`，然后把新数量记下。

- [ ] **Step 1: 写失败的测试** `tests/challenge_pact/test_settlement.lua`

```lua
local T = require("pact.tables")
local L = require("pact.ledger")
local St = require("pact.state")
local S = require("pact.settlement")

-- 守约日：一档只发补剂，上限不涨
reset(); stub.day = 2; stub.hour = 1
St.sign("vegetarian"); St.on_day_start()
S.on_day_start(1)
eq(L.marker(), 1, "灾变那一天只写标记")
S.on_day_start(2)
eq(#called("inv.add"), 1, "一档只有补剂")
eq(called("inv.add")[1][1], "item:pact_tonic_t1_d2")
deep(called("inv.add")[1][3], { drop = true }, "放不下就放脚边")
eq(L.streaks().keep, 1); eq(St.get().cap.up, 0, "一档不涨上限")
eq(L.marker(), 2)
eq(profile.get("best_vegetarian"), 1, "个人纪录")

-- 守约到三档：补剂、材料、上限、庇佑、进阶奖都对；背包是满的
reset(); stub.day = 2; stub.hour = 1
stub.bag_space = 0
stub.random = { 1, 2, 1, 2, 1, 2, 1, 3, 4 }
St.sign("vegetarian"); St.on_day_start(); S.on_day_start(1)
for d = 2, 6 do S.on_day_start(d) end
eq(#called("inv.add"), 11, "前两天只有补剂，第 3 到 5 天各是补剂加两件常见材料")
eq(T.tier_of(L.streaks().keep), 2, "第 5 天是二档")
eq(St.get().unlocked.ration, true, "第一次进二档解锁干粮")
eq(#called("recipe.unlock"), 1)
S.on_day_start(7)                          -- 第 6 天：进三档
eq(#called("inv.add"), 15, "补剂加两件常见、一件中级")
local last = called("inv.add")
eq(last[12][1], "item:pact_tonic_t3_d2"); eq(last[13][1], 20001)
eq(last[14][1], 20004); eq(last[15][1], 20210)
eq(L.streaks().keep, 6); eq(St.get().cap.up, 1, "三档每天 +1")
eq(St.get().unlocked.tea, nil)
local tonics = 0
for _, it in ipairs(stub.bag) do if it.item:sub(1, 15) == "item:pact_tonic" then tonics = tonics + it.count end end
eq(tonics, 6, "背包是满的，补剂照样到手")
S.reconcile(7, 1)
eq(buff.has(actor.player(), "buff:pact_ward_3"), true, "三档庇佑")
eq(buff.has(actor.player(), "buff:pact_cap_up_01"), true, "上限特质挂上了")

-- 当场破戒：连续第 2 天，重度契约
reset(); stub.day = 10; stub.hour = 13
stub.attrs = { satiety = 80, morale = 35, stamina = 25, vitality = 80 }
St.sign("nocraft"); St.on_day_start()
L.mark(9, "break", 9)
S.on_violation("nocraft", 10, 13, "brk_craft")
eq(stub.attrs.morale, 30, "心态 35 扣 20，只扣到 30")
eq(stub.attrs.stamina, 25, "精力不到 30 不扣")
eq(stub.attrs.vitality, 80, "不扣生命")
eq(stub.attrs.satiety, 80, "二档只扣心态和精力")
eq(#called("attr.add"), 1, "心态扣了一次，精力不到 30 不扣")
eq(buff.has(actor.player(), "buff:pact_backlash_2"), true)
eq(#called("buff.add"), 1)
eq(St.get().cap.down, 2, "不做东西是重度，二档扣 2")
deep(L.streaks(), { keep = 0, brk = 2 })
eq(stub.hints[1][1], "brk_craft"); eq(stub.hints[1][2], 2, "飘字里是连续天数")
S.on_violation("nocraft", 10, 20, "brk_craft")
eq(stub.attrs.morale, 30, "再犯只扣 3，但已经到 30，不再调")
eq(#called("attr.add"), 1); eq(#called("buff.add"), 1, "再犯不再挂反噬")

-- 日末判定：每天出门，第三天没出门
reset(); stub.day = 4; stub.hour = 0
St.sign("goout"); St.on_day_start(); S.on_day_start(1)
S.on_met("goout", 1, 10); S.on_day_start(2)
S.on_met("goout", 2, 11); S.on_day_start(3)
eq(L.streaks().keep, 2)
S.on_day_start(4)
eq(L.get(3).v, "break", "第 3 天没出门")
eq(buff.has(actor.player(), "buff:pact_backlash_1"), true)
eq(stub.attrs.morale, 70)

-- 毁约
reset(); stub.day = 20; stub.hour = 5
St.sign("vegetarian"); St.on_day_start()
local s = store.get("pact_state"); s.cap.up = 30; store.set("pact_state", s)
S.void_now(20)
eq(St.get().st, "voided"); eq(St.get().cap.up, 0); eq(St.get().cap.down, 10, "中度落到 −10")
eq(buff.has(actor.player(), "buff:pact_brand_1"), true)
eq(#called("buff.add") + #called("buff.remove"), 1, "一次事件内做得完")

-- 飘字在 1 点才发
reset(); stub.day = 2; stub.hour = 0
St.sign("vegetarian"); St.on_day_start(); S.on_day_start(1)
S.on_day_start(2)
eq(#stub.hints, 0, "0 点不发")
S.flush_hints(1)
eq(stub.hints[1][1], "keep_day"); eq(stub.hints[1][2], 1); eq(stub.hints[1][3], 1, "第 1 天，一档")

-- 防御装置原地升级
reset(); stub.day = 3; stub.hour = 9
St.sign("nodefense"); St.on_day_start()
local id = require("pact.contracts").DEFENSE[1]
S.poll_defense(3)
stub.handles[id] = { 5, 6 }
S.poll_defense(3)
eq(L.get(3).v, "break", "多出来两件防御装置")
```

- [ ] **Step 2: 跑一遍确认失败**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `FAIL test_settlement.lua`，`module 'pact.settlement' not found`

- [ ] **Step 3: 实现 `settlement.lua`**（接口多，拆成两个文件也行：`settlement.lua` 管结算，`penalty.lua` 管惩罚和毁约；每个不超过 300 行）

- [ ] **Step 4: 跑到通过**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `8 passed, 0 failed`

Run: `uv run --no-project --with jsonschema python tests/challenge_pact/test_data.py`
Expected: `DATA_OK`（这一步起第 5 条断言真正在查脚本里用到的飘字键）

- [ ] **Step 5: 提交检查点**

---

### Task 9: 回档、落在 0 点、被跳过的日子

**Files:**
- Modify: `tests/challenge_pact/sandbox.lua`（加 `reset_writes()`）
- Test: `tests/challenge_pact/test_rewind.lua`（要改就改 `ledger.lua`、`settlement.lua`）

**Interfaces:**
- Consumes：Task 4、Task 8 的接口。
- Produces：沙盒新全局 `reset_writes()`：清 `called` 的记录、`stub.buffs`、`stub.hints`、`stub.ui_*`，不动 `store`、`counter`、`profile`、`stub.bag`。`settlement.reconcile` 满足下面的行为；`main.lua` 读档后会调它，截断在加载阶段做。

- [ ] **Step 1: 写失败的测试** `tests/challenge_pact/test_rewind.lua`

```lua
local L = require("pact.ledger")
local St = require("pact.state")
local S = require("pact.settlement")
local function keep_days(n)                  -- 立约并结算到第 n 天，标记 = n + 1
  stub.day = 2; stub.hour = 1
  St.sign("vegetarian"); St.on_day_start(); S.on_day_start(1)
  for d = 2, n + 1 do S.on_day_start(d) end
end

-- 翻回前几天，落在第 6 天 0 点：第 5 天的奖励被存档退回去了，补发一次，只补一次
reset(); keep_days(5)
eq(#called("inv.add"), 5)
reset_writes()
stub.day = 6; stub.hour = 0
counter.set("pact_settled_day", 5)           -- 标记随存档退回到 5
S.reconcile(6, 0)
eq(#called("inv.add"), 1, "补发第 5 天的补剂")
eq(L.marker(), 6)
S.reconcile(6, 1)
eq(#called("inv.add"), 1, "不重复补发")
local n = 0
for _, e in ipairs(St.get().log) do
  if e.kind == "keep" and e.d == 5 then n = n + 1 end
end
eq(n, 1, "日志不重复记")

-- 翻回当天 0 点：当天下午的破戒作废，不熬夜的 0 点检查补做
reset(); stub.day = 9; stub.hour = 0
St.sign("nomidnight"); St.on_day_start()
L.mark_break(9, 13)
L.truncate(9, 0)
stub.sleeping = false
S.reconcile(9, 0)
eq(L.get(9).h, 0, "下午那条没了，换成 0 点这次")
eq(stub.attrs.morale, 70, "只罚了一次")

reset(); stub.day = 9; stub.hour = 0
St.sign("nomidnight"); St.on_day_start()
L.mark_break(9, 0)                            -- 真实的 0 点检查已经罚过
S.reconcile(9, 0)
eq(stub.attrs.morale, 80, "0 点已经罚过就不再罚")

-- 平常读档：什么都不重复
reset(); keep_days(8)
local before = #called("inv.add")
stub.day = 9; stub.hour = 7
S.reconcile(9, 7)
eq(#called("inv.add"), before, "平常读档不补发")

-- 被跳过的日子按顺延：不奖不罚，不打断连续
reset(); stub.day = 3; stub.hour = 1
St.sign("vegetarian"); St.on_day_start(); S.on_day_start(1); S.on_day_start(2); S.on_day_start(3)
stub.day = 10; stub.hour = 0
S.on_day_start(10)                            -- 第 3–8 天被跳过，第 9 天也按顺延
for d = 3, 9 do eq(L.get(d).v, "pass", "第 " .. d .. " 天顺延") end
eq(L.streaks().keep, 2, "跳过的日子不增不减")
eq(#called("inv.add"), 2, "跳过的日子不发补剂")

-- 事件丢了：第 4 天的开始没收到，第 4 天 2 点补上
reset(); stub.day = 3; stub.hour = 1
St.sign("vegetarian"); St.on_day_start(); S.on_day_start(1); S.on_day_start(2); S.on_day_start(3)
stub.day = 4; stub.hour = 2
S.reconcile(4, 2)
eq(L.marker(), 4, "补做了第 3 天的结算")
eq(L.get(3).v, "keep")
eq(#called("inv.add"), 5, "第 1、2 天各一瓶，第 3 天进二档：一瓶加两件材料")
```

- [ ] **Step 2: 跑一遍确认失败**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `FAIL test_rewind.lua`，`reset_writes` 是 `nil`

- [ ] **Step 3: 加 `reset_writes()`，改 `settlement.lua` 和 `ledger.lua` 直到通过**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `9 passed, 0 failed`

- [ ] **Step 4: 提交检查点**

---

### Task 10: 忌口速查表

**Files:**
- Create: `mods/challenge_pact/scripts/pact/quickref.lua`
- Test: `tests/challenge_pact/test_quickref.lua`

**Interfaces:**
- Consumes：`judge.item_verdict`、`judge.own`、`contracts.HOME_STORAGE`、`ledger.met`。
- Produces（`require("pact.quickref")`）：

```lua
function Q.build(key)
  --> 禁止型：{ banned = { { item = , count = }, … }, allowed = {…}, more_banned = n, more_allowed = n }
  --> 嗜酒如命：{ todo = {…}, more_todo = n, done = 布尔 }
```

- 来源是背包加上家里储物家具里的东西，同一种合并计数，只留食物和药品，按物品编号升序排（`item:pact_` 开头的排在最后）。每栏最多 30 行，多出来的数目写进 `more_*`。一个食物都没有时两栏是空表。

- [ ] **Step 1: 写失败的测试** `tests/challenge_pact/test_quickref.lua`

```lua
local Q = require("pact.quickref")

reset()
stub.items = { [2110] = { kind = "food", sub = 2 }, [2502] = { kind = "food", sub = 1 },
               [2400] = { kind = "medicine", sub = 0 }, [20001] = { kind = "material", sub = 0 } }
stub.bag = { { item = 2110, count = 1 }, { item = 2502, count = 3 }, { item = 2400, count = 2 }, { item = 20001, count = 9 } }
local id = require("pact.contracts").HOME_STORAGE[1]
stub.handles[id] = { 77 }
stub.storage[77] = { { item = 2110, count = 2 }, { item = 2502, count = 1 } }
local r = Q.build("vegetarian")
deep(r.banned, { { item = 2110, count = 3 } }, "背包和家里合并")
deep(r.allowed, { { item = 2400, count = 2 }, { item = 2502, count = 4 } }, "药品也列，按编号升序")
eq(r.more_banned, 0); eq(r.more_allowed, 0)

reset()
stub.items = { [2158] = { kind = "food", sub = 10 } }
stub.bag = { { item = 2158, count = 1 } }
eq(Q.build("boozer").done, false, "今天还没喝")
deep(Q.build("boozer").todo, { { item = 2158, count = 1 } })
require("pact.ledger").set_met(3, 9); stub.day = 3
eq(Q.build("boozer").done, true)

reset()
eq(#Q.build("vegetarian").banned, 0, "背包空、家里空")

reset()
stub.items, stub.bag = {}, {}
for i = 1, 35 do
  local ref = 30000 + i
  stub.items[ref] = { kind = "food", sub = 2 }
  stub.bag[#stub.bag + 1] = { item = ref, count = 1 }
end
r = Q.build("vegetarian")
eq(#r.banned, 30, "每栏最多 30 行"); eq(r.more_banned, 5)
```

- [ ] **Step 2: 跑一遍确认失败**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `FAIL test_quickref.lua`，`module 'pact.quickref' not found`

- [ ] **Step 3: 实现 `quickref.lua`**（遍历家里的储物家具用 `pcall` 包住；步数超了就退到只查背包，两栏照常返回）

- [ ] **Step 4: 跑到通过**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `10 passed, 0 failed`

- [ ] **Step 5: 提交检查点**

---

### Task 11: 三个窗口

**Files:**
- Create: `mods/challenge_pact/data/pact_windows.json`
- Create: `mods/challenge_pact/scripts/pact/windows.lua`
- Test: `tests/challenge_pact/test_windows.lua`、`tests/challenge_pact/test_windows_data.py`

**Interfaces:**
- Consumes：`state`、`ledger`、`tables`、`settlement`、`quickref`。
- Produces（数据里窗口写 `"script": "pact.windows"`，模块返回带 `on_ui` 的表）：

```lua
function W.on_ui(e)     -- e.win 取 pact_sign / pact_panel / pact_void_confirm
```

- **立约页 `pact_sign`**（`size` `l`，不写 `menuEntry` / `gameEntry`）：
  - 两行说明。一个绑窗口数据的 `select`，`id` 和 `name` 都是 `pick`，15 个选项（每条「名字 ★难度」）。页签五个：忌口、束手、出行、清修、奖惩说明。前四个每个契约四行文字（规矩、算破戒、不算或顺延、提示，照设计稿契约清单逐条抄，中英各一份）加一个脚本按钮，`id` 是 `pick_<key>`。奖惩说明放五档天数、上限、补剂、庇佑、惩罚的通用说明和倍率规则。底部按钮 `sign`（立约）、`later`（暂不立约）。
  - `on_ui`：`e.open` 时把 `pick` 设成 1。`pick_<key>`：`ui.set(e.win, "pick", 序号)`。模块变量记住当前的 `pick`。`sign`：按它 `St.sign`，成功就 `ui.close`。`later`：`St.set_prompted()` 后 `ui.close`。
- **契约页 `pact_panel`**（`size` `m`，`gameEntry: true`）：两个页签。
  - 「契约」页签：契约名（15 个 `text`，`visibleIf` 是 `win.ck eq 序号`）；状态行是带数字的 `text`：守约第 `{0}` 天 · `{1}` 档、破戒连续 `{0}` 天、契约上限 饱腹 `{0}` 心态 `{1}` 精力 `{2}` 生命 `{3}`、距下一档还差 `{0}` 天；今日状态三个 `text`，`visibleIf` 是 `win.today eq 0 / 1 / 2`；当前档奖励和惩罚各五套 `text`，`visibleIf` 是 `win.tier eq N`，数字走 `args`；日志是一个 `list`（`maxRows` 20，模板里 `text` 显示 `row.day`，六个 `badge` 按 `row.k eq 1..6` 显示，`itemSlot` 的 `visibleIf` 是 `row.has_item has`）；个人纪录一行。按钮 `void`（`visibleIf` 是 `win.st eq 2`）、`swap` 和 `drop`（`win.st eq 1`）、`sign_entry`（`win.can_sign eq 1`）、`refresh`、`close`。
  - 「忌口速查」页签：两个 `list`（`banned`、`allowed`，`maxRows` 30，模板是 `itemSlot` 带 `itemBind` 和 `countBind`）和两行「还有 `{0}` 种」；嗜酒如命用 `todo` 一个 `list` 加一行今日状态；这条契约没有速查表时显示一句说明（`visibleIf` 是 `win.qr eq 0`）。
  - `on_ui`：`e.open` 时 `ui.set` 写 `ck`、`st`（0 没立约 / 1 窗口期 / 2 生效 / 3 已毁约）、`tier`、`today`（0 没契约 / 1 守约中 / 2 今天已破戒）、`qr`（六条契约是 1）、`can_sign`、`keep` 和各数字；`refresh` 重写一遍。`void`：`ui.open("pact_void_confirm", { …毁约要扣的数字… })`。`swap`：`ui.open("pact_sign", { pick = 当前序号 })`。`drop`：`St.drop()` 后 `ui.close`。`sign_entry`：`ui.open("pact_sign", { pick = 1 })`。
- **毁约确认页 `pact_void_confirm`**（`size` `s`）：列出这次毁约的结果（上限落到 `{0}`、烙印 6 天的四项效果、本局不能再立约），按钮 `void_yes`、`void_no`。`void_yes`：`settlement.void_now(time.day())`，然后关掉两个窗口。`void_no`：`ui.close("pact_void_confirm")`。
- 脚本往窗口里只写数字和布尔。所有文字都在数据里，中英各一份。

- [ ] **Step 1: 写失败的测试** `tests/challenge_pact/test_windows.lua`

```lua
local W = require("pact.windows")
local St = require("pact.state")
local function last_set(win, path)
  for i = #stub.ui_set, 1, -1 do
    if stub.ui_set[i][1] == win and stub.ui_set[i][2] == path then return stub.ui_set[i][3] end
  end
end

-- 打开契约页：填好状态和数字
reset(); stub.day = 10; stub.hour = 9
St.sign("vegetarian"); St.on_day_start()
require("pact.ledger").mark(2, "keep", 0); require("pact.ledger").mark(3, "keep", 0)
W.on_ui({ win = "pact_panel", open = true })
eq(last_set("pact_panel", "ck"), 1, "第一条契约")
eq(last_set("pact_panel", "st"), 2, "生效中")
eq(last_set("pact_panel", "tier"), 1); eq(last_set("pact_panel", "keep"), 2)
eq(last_set("pact_panel", "today"), 1, "今天守约中"); eq(last_set("pact_panel", "qr"), 1, "素食主义者有速查表")

-- 立约页：选第 5 条并立约
reset(); stub.day = 0; stub.hour = 3
W.on_ui({ win = "pact_sign", open = true })
eq(last_set("pact_sign", "pick"), 1)
W.on_ui({ win = "pact_sign", node = "pick_carnivore" })
eq(last_set("pact_sign", "pick"), 5)
W.on_ui({ win = "pact_sign", node = "sign" })
eq(St.get().contract, "carnivore"); eq(stub.ui_closed[#stub.ui_closed], "pact_sign")

-- 暂不立约：之后不再自动弹
reset()
W.on_ui({ win = "pact_sign", open = true }); W.on_ui({ win = "pact_sign", node = "later" })
eq(St.take_open(0, "pre"), false)

-- 毁约：先开确认页，确认后才执行
reset(); stub.day = 20; stub.hour = 5
St.sign("vegetarian"); St.on_day_start()
W.on_ui({ win = "pact_panel", open = true }); W.on_ui({ win = "pact_panel", node = "void" })
eq(St.get().st, "active", "没确认之前不动")
eq(stub.ui_open[#stub.ui_open][1], "pact_void_confirm")
W.on_ui({ win = "pact_void_confirm", node = "void_no" })
eq(St.get().st, "active")
W.on_ui({ win = "pact_panel", node = "void" }); W.on_ui({ win = "pact_void_confirm", node = "void_yes" })
eq(St.get().st, "voided")

-- 速查表
reset(); stub.day = 5; stub.hour = 5
St.sign("vegetarian"); St.on_day_start()
stub.items = { [2110] = { kind = "food", sub = 2 } }; stub.bag = { { item = 2110, count = 2 } }
W.on_ui({ win = "pact_panel", open = true })
eq(last_set("pact_panel", "banned")[1].item, 2110)
```

- [ ] **Step 2: 写失败的测试** `tests/challenge_pact/test_windows_data.py`

读 `pact_windows.json`，断言并打印 `WINDOWS_OK` 或 `WINDOWS_FAIL <原因>`：

1. 窗口的键恰好是 `pact_sign`、`pact_panel`、`pact_void_confirm`、`pact_widget`；`pact_panel` 有 `gameEntry: true`；其余三个没有。
2. `pact_sign` 里 `select` 控件有 15 个选项，每个选项的文字里有且只有一组 ★（1–4 个），个数和 `contracts.lua` 里的 `C.DIFF` 一致（从 Lua 文件里用正则读出来对比）。
3. `pact_sign` 里 `id` 是 `pick_<key>` 的按钮恰好 15 个，`key` 和 `C.ORDER` 一致。
4. `pact_panel` 里三个 `list` 的 `maxRows` 是 20、30、30（日志、不能吃、能吃），`itemBind` / `countBind` 绑的字段名是 `item` / `count`，绑的是 `row`。
5. 所有 `visibleIf` / `enabledIf` 的 `op` 只取 `has`、`not`、`eq`、`ne`、`gte`、`lte`；`has` / `not` 不带 `value`，其余必带整数 `value`。
6. 所有 `text` 组件中英文的填空位数相等，填空位数不超过 `args` 的个数。
7. 所有 `text`、`badge`、按钮的文字只有 `zh` 和 `en` 两个键。

这一任务写完 `pact_windows.json` 时先放一个空的 `pact_widget` 占位，Task 12 再填，第 1 条才过得了。

- [ ] **Step 3: 跑一遍确认失败**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `FAIL test_windows.lua`

Run: `uv run --no-project --with jsonschema python tests/challenge_pact/test_windows_data.py`
Expected: `WINDOWS_FAIL 找不到 pact_windows.json`

- [ ] **Step 4: 写 `pact_windows.json` 和 `windows.lua`**

- [ ] **Step 5: 跑到通过，再过 schema 和官方校验**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `11 passed, 0 failed`

Run: `uv run --no-project --with jsonschema python tests/challenge_pact/test_windows_data.py`
Expected: `WINDOWS_OK`

Run: `uv run --no-project --with jsonschema python tests/challenge_pact/check_schema.py`
Expected: `SCHEMA_OK 4`

Run: `powershell -NoProfile -ExecutionPolicy Bypass -File tools\validate.ps1 -ModFolder challenge_pact`
Expected: `VALIDATE_EXIT=0`，本 Mod `loaded`、`Problems` 为 0。

- [ ] **Step 6: 提交检查点**

---

### Task 12: 小部件

**Files:**
- Modify: `mods/challenge_pact/data/pact_windows.json`（把占位的 `pact_widget` 填成真的）
- Create: `mods/challenge_pact/scripts/pact/widget.lua`
- Test: `tests/challenge_pact/test_widget.lua`

**Interfaces:**
- Consumes：`state`、`ledger`、`tables`。
- Produces（`require("pact.widget")`）：

```lua
function W.values()      --> { ck = , keep = , tier = , today = 0|1|2, bbreak = , prog = , prog_max = , show = 0|1 }
function W.refresh()     -- 契约生效中就 ui.set 刷新；小部件没开着 ui.set 返回 not_open，不用管
function W.open()        -- ui.open("pact_widget", W.values())
```

- 小部件 `pact_widget`（`mode: widget`，`size` `m`，`script: pact.widget`，不带按钮）：15 个契约名 `text`（`visibleIf` 是 `win.ck eq 序号`）；「守约第 `{0}` 天 · `{1}` 档」（`win.today eq 1`）；红字「今日已破戒 · 连续第 `{0}` 天」（`win.today eq 2`，`tone: bad`）；一个 `progress`：`bind` 写字符串 `"win"`、`name` 写 `prog`（进度条的 `bind` 是字符串，不收对象），`max` 写 `{ "bind": "win", "name": "prog_max" }`。`prog` 是本档已经守了几天，`prog_max` 是本档的总天数，五档写 1。

- [ ] **Step 1: 写失败的测试** `tests/challenge_pact/test_widget.lua`

```lua
local W = require("pact.widget")
local St = require("pact.state")
local L = require("pact.ledger")

reset()
eq(W.values().show, 0, "没立约不显示")
St.sign("vegetarian")
eq(W.values().show, 0, "窗口期也不显示")
St.on_day_start()
for d = 1, 6 do L.mark(d, "keep", 0) end      -- 守约 6 天，三档
stub.day = 7; stub.hour = 9
deep(W.values(), { ck = 1, keep = 6, tier = 3, today = 1, bbreak = 0, prog = 1, prog_max = 5, show = 1 })
L.mark_break(7, 10)
eq(W.values().today, 2, "今天破戒了"); eq(W.values().bbreak, 1)
reset()
St.sign("nodefense"); St.on_day_start(); stub.day = 30
for d = 1, 40 do L.mark(d, "keep", 0) end
eq(W.values().tier, 5); eq(W.values().prog_max, 1, "五档进度条写死满")
```

- [ ] **Step 2: 跑一遍确认失败**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `FAIL test_widget.lua`，`module 'pact.widget' not found`

- [ ] **Step 3: 写 `pact_widget` 和 `widget.lua`**

- [ ] **Step 4: 跑到通过**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `12 passed, 0 failed`

Run: `uv run --no-project --with jsonschema python tests/challenge_pact/test_windows_data.py`
Expected: `WINDOWS_OK`

- [ ] **Step 5: 提交检查点**

---

### Task 13: 入口接线

**Files:**
- Modify: `mods/challenge_pact/scripts/main.lua`（重写）
- Modify: `tests/challenge_pact/sandbox.lua`（加 `reload_main()`）
- Test: `tests/challenge_pact/test_main.lua`

**Interfaces:**
- Consumes：前面所有模块。
- Produces：数据里 `script` 指向的模块 `pact.windows`、`pact.widget` 在加载阶段被 `require`；下面的事件都接上了。沙盒新全局 `reload_main()`：清掉已登记的事件处理函数和对 `main` 的缓存，重新跑一遍 `main.lua`，模拟进局时的加载阶段。

- **加载阶段**（`main.lua` 顶层，按这个顺序）：`require` 两个条目模块；`ledger.truncate(time.day(), time.hour())`；`state.detect_round(time.day(), time.phase())`；契约生效中就 `widget.open()`；`event.on` 订阅下面的事件；`time.after(10, "pact_flush")`。加载阶段不调任何别的写接口。
- **`flush()`**（下面每个处理函数开头都先调它）：`state.take_open` 为真就 `ui.open("pact_sign", { pick = 1 })`，被挡住就留着下个整点再试，最多试 12 次；`settlement.reconcile(time.day(), time.hour())`；`widget.refresh()`。

| 事件 | 做什么 |
|---|---|
| `game_start` | `state.reset_round()`、`ledger.reset()`、`counter.set("pact_settled_day", 0)`、`state.request_open()` |
| `day_start` | `state.on_day_start()`；契约刚生效就 `widget.open()`；`settlement.on_day_start(e.day)` |
| `hour_start`、`map_change`、`timer`（`e.tag == "pact_flush"`） | `flush()` |
| `item_used` | `item.info(e.item)`；`judge.item_verdict` 是 `banned` 就 `settlement.on_violation(key, 今天, 现在几点, judge.text_key(key, "item_used"), e.item)`；是 `met` 就 `settlement.on_met(key, 今天, 现在几点)` |
| `craft_done`、`cook_done`（`e.furniture`）、`plant_sow`、`plant_harvest` | 对应的 `judge.*_verdict` 为 `banned` 就 `on_violation`，飘字键用 `judge.text_key` |
| `furniture_built` | `settlement.note_built(e.furniture)`；`judge.build_verdict` 为 `banned` 就 `on_violation` |
| `explore_start` | `judge.explore_verdict(key, time.hour())`：`banned` 就 `on_violation`，`met` 就 `on_met` |
| `trade_done`、`order_done`、`neighbor_gift` | `judge.trade_verdict` 为 `banned` 就 `on_violation` |
| `hour_start` | `settlement.poll_defense(今天)`；`ledger.wave_sample(e.day, wave.get() 的 state 是 fighting 或 charge, e.skipped or 0)`；`e.hour == 0` 且契约是不熬夜就 `settlement.midnight_check(今天)`；`e.hour >= 1` 就 `settlement.flush_hints(e.hour)` |

- 契约不是生效中时，除了 `game_start`、`flush`、窗口按钮，上面的处理函数一律直接返回。
- 一个 `hour_start` 里既有 `flush` 又有上面这几件事：`buff` 加删的额度先留给 `flush` 里的 `reconcile`，把剩下几次告诉它。

- [ ] **Step 1: 写失败的测试** `tests/challenge_pact/test_main.lua`

```lua
local St = require("pact.state")
local L = require("pact.ledger")

-- 新档：第一次进局弹立约页
reset(); stub.day = 0; stub.hour = 3; stub.phase = "pre"
reload_main()
fire("game_start", { turn = 0, reason = "new" })
fire("hour_start", { day = 0, hour = 3 })
eq(stub.ui_open[1][1], "pact_sign", "弹了立约页"); eq(stub.ui_open[1][2].pick, 1)

-- 旧档：不弹
reset(); stub.day = 30; stub.hour = 9; stub.phase = "post"
reload_main()
fire("hour_start", { day = 30, hour = 9 })
eq(#stub.ui_open, 0, "旧档不弹")

-- 从灾变重启：没有 game_start 也认得出来
reset(); stub.day = 9; stub.hour = 9; stub.phase = "post"
St.sign("vegetarian"); St.on_day_start(); L.mark(5, "keep", 0)
stub.day = 1; stub.hour = 0
reload_main()
fire("hour_start", { day = 1, hour = 0 })
eq(St.get(), nil, "当成新一轮"); eq(stub.ui_open[1][1], "pact_sign")

-- 一条完整的线：立约、灾变、守约三天、破戒、再守约
reset(); stub.day = 0; stub.hour = 3; stub.phase = "pre"
reload_main()
fire("game_start", { turn = 0, reason = "new" }); fire("hour_start", { day = 0, hour = 3 })
require("pact.windows").on_ui({ win = "pact_sign", node = "sign" })     -- 默认选第 1 条：素食主义者
eq(St.get().st, "window")
stub.phase = "post"; stub.day = 1; stub.hour = 0
fire("day_start", { day = 1 })
eq(St.get().st, "active", "灾变那一刻生效")
eq(stub.ui_open[#stub.ui_open][1], "pact_widget", "小部件打开了")
for d = 2, 4 do
  stub.day = d; stub.hour = 0; fire("day_start", { day = d })
  stub.hour = 1; fire("hour_start", { day = d, hour = 1 })
end
eq(L.streaks().keep, 3)
stub.items = { [2110] = { kind = "food", sub = 2 } }
fire("item_used", { item = 2110, used_up = true })
eq(L.get(4).v, "break", "吃了肉"); eq(stub.attrs.morale, 70); eq(L.streaks().keep, 0)
stub.day = 5; stub.hour = 0; fire("day_start", { day = 5 })
stub.hour = 1; fire("hour_start", { day = 5, hour = 1 })
eq(L.streaks().keep, 0, "破戒那天不算守约")
stub.day = 6; stub.hour = 0; fire("day_start", { day = 6 })
stub.hour = 1; fire("hour_start", { day = 6, hour = 1 })
eq(L.streaks().keep, 1, "重新开始数")

-- 不熬夜：0 点醒着就破戒
reset(); stub.day = 4; stub.hour = 0; stub.phase = "post"
St.sign("nomidnight"); St.on_day_start()
reload_main()
stub.sleeping = false
fire("hour_start", { day = 4, hour = 0 })
eq(L.get(4).v, "break")
```

- [ ] **Step 2: 跑一遍确认失败**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `FAIL test_main.lua`（`main` 还是空的，什么都没发生）

- [ ] **Step 3: 实现 `main.lua`，给沙盒加 `reload_main()`**

- [ ] **Step 4: 跑到通过**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `13 passed, 0 failed`

Run: `uv run --no-project --with jsonschema python tests/challenge_pact/test_data.py`
Expected: `DATA_OK`

- [ ] **Step 5: 提交检查点**

---

### Task 14: 诊断开关与实测清单

**Files:**
- Create: `mods/challenge_pact/scripts/pact/diag.lua`
- Modify: `mods/challenge_pact/scripts/main.lua`（接上 `diag`）
- Create: `docs/challenge_pact/manual-checks.md`

**Interfaces:**
- Produces：`diag` 模块，`diag.on` 是开关常量（默认 `false`）。`diag.log(name, ...)` 在开关打开时 `print("[pact] " .. name, ...)`。

- 诊断要打出来的，每项一条、带事件名和全部字段：`item_used`（物品、大类、分类）、`pet_interact`、`craft_done`（配方编号）、`cook_done`（灶台编号）、`plant_sow` / `plant_harvest`（带 `by`）、`furniture_built`、`trade_done`（`kind`）、`game_start`、每次 `day_start` / `hour_start`（天数、钟点、`skipped`）、第一次 `flush` 时 `ui.open` 的返回值、`wave.get()` 的 `state`。
- `manual-checks.md` 是给用户的实测清单，分两部分：

**A. 「未确认项」的探针**（诊断开关打开，做完把 `Player.log` 里 `[pact]` 开头的行交回来）

1. 喂宠物一块肉、给捕鼠笼下饵：看有没有打出 `item_used`，以及前后有没有 `pet_interact`。
2. 用榨汁机、咖啡机各做一次，用粉碎机、压制机各做一次：看 `cook_done` / `craft_done` 有没有打出来、带什么编号。
3. 新档第一次进局：立约页是立刻弹的，还是等了一会儿；`ui.open` 的返回值是什么。
4. 在交易点的货架换一次货：有没有 `trade_done`。
5. 翻回前一天一次：看 `day_start` / `hour_start` 的顺序，以及能不能翻到当天的 0 点。
6. 直接开一个无尽、休闲新档：看 `game_start` 什么时候来。
7. 让机器人播种、收获一次：看 `by`。

**B. 功能验收**（诊断开关关掉）

1. 新档弹立约页；旧档不弹；选一条、换一条、暂不立约。
2. 15 条契约各破戒一次：飘字写对了原因和天数，扣属性到 30 为止，反噬挂上，庇佑没了，小部件变红。
3. 守约跨过第 3、6、11、21 天：进档提示、补剂、材料、庇佑、上限都对；二、四、五档各解锁一条配方。
4. 打开契约页和忌口速查表：两栏的内容、家里冰箱里的东西、「还有 N 种」。
5. 毁约一次：确认页的数字、烙印 6 天、上限落点、本局不能再立约。
6. 翻回前几天、翻回本轮第一页、大重生、从灾变重启各做一次。
7. 停用 Mod 后读档不报错；重新启用后进度恢复。
8. 喂宠物、下饵之后不算破戒；如果算了，回来改 `judge.lua`。

- [ ] **Step 1: 写 `diag.lua`，接进 `main.lua`**

- [ ] **Step 2: 跑全部测试，确认没改坏**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `13 passed, 0 failed`

- [ ] **Step 3: 部署到游戏目录，写 `manual-checks.md`**

先确认游戏关着，然后：

Run: `powershell -NoProfile -Command "Copy-Item -Recurse -Force 'E:\Game\Mod\survivallog-workshop-mods\mods\challenge_pact' 'E:\SteamLibrary\steamapps\common\Survival Log\Mods\'"`
Expected: 游戏的 `Mods\challenge_pact\mod.json` 存在，和仓库里的一样。

清单开头写明怎么打开开发者模式：Mod 管理 → 这个 Mod 的详情 → 开发者模式，重启游戏；之后改了脚本读一次档就生效。

- [ ] **Step 4: 提交检查点**

---

### Task 15: 收尾校验

**Files:**
- Modify: `mods/challenge_pact/scripts/pact/diag.lua`（`on` 改回 `false`）
- Modify: 按实测结果改 `judge.lua`、`contracts.lua`、`pact_windows.json` 的文字

- [ ] **Step 1: 按 `manual-checks.md` A 部分回来的结果改规则**

喂宠物、下饵、榨汁咖啡、粉碎压制、交易点这几处，按实测结果决定 `judge.lua` 里留不留例外；规则改了就同步改 `test_judge.lua`、设计稿契约清单和立约页的文字。

- [ ] **Step 2: 全部检查**

Run: `uv run --no-project --with lupa python tests/challenge_pact/run.py`
Expected: `13 passed, 0 failed`

Run: `uv run --no-project --with jsonschema python tests/challenge_pact/test_data.py`
Expected: `DATA_OK`

Run: `uv run --no-project --with jsonschema python tests/challenge_pact/test_windows_data.py`
Expected: `WINDOWS_OK`

Run: `uv run --no-project --with jsonschema python tests/challenge_pact/check_schema.py`
Expected: `SCHEMA_OK 5`

Run: `grep -rn "print(" mods/challenge_pact/scripts`
Expected: 只有 `diag.lua` 里有。

Run: `powershell -NoProfile -ExecutionPolicy Bypass -File tools\validate.ps1 -ModFolder challenge_pact`
Expected: `VALIDATE_EXIT=0`，本 Mod `loaded`、`Problems` 0、`Resources` 0。

- [ ] **Step 3: 提交检查点**（工坊发布不在这个计划里，要用户另外明确要求）
