# 难度超频包·硬核版 设计（官方格式数据 Mod）

日期：2026-12-16，2026-12-17 改范围 ｜ 状态：已获用户认可；版本号 `1.0.0` 由用户指定

**范围变更（2026-12-17，用户决定）**：只改尸潮。原设计里的零星丧尸、宠物两条删掉，不属于本 Mod。

## 意图

官方创意工坊征集第 10 条「难度超频包」的硬核版。本 Mod 只做尸潮：把「尸潮强度」规则顶到官方允许的最强一端，给嫌原版不够难的玩家。

走游戏原生 Mod 格式（游戏 1.2.24330，format 23），不上 BepInEx，玩家订阅即用。

## 目标 / 非目标 / 反目标

**目标**

- 纯数据 Mod：`mod.json` + `data/rules.json`，无脚本、无资源。
- 尸潮两项规则取官方上限（见「定稿」）。
- 简介按官方守则写实话：改了什么、倍率乘在玩家难度上且有封顶、挑战里不生效。

**非目标**

- 零星丧尸、宠物：用户 2026-12-17 明确不要。
- 休闲版；其它难度规则（备灾时长、生存消耗、探索物资、电力、种植、经济、初始资金）。
- 工坊发布物料（`item.vdf`、预览图、`publish.cmd`）：发布须用户明确要求。

**反目标**

- 超出官方取值范围：越界字段整项跳过，等于没改；绕过限制违反官方守则第 5 条。
- 冒充官方，或在游戏内文本里放联系方式、推广（守则 4、6）。
- 发布后改 `id`（守则 1）。
- 把本机绝对路径带进发布文件（如指向游戏目录的 `$schema`）。

## 约束（官方手册 `_Guide/ModFormatGuide_zh.md` §12）

- `rules.siege` 要 `format: 23`，本版本游戏最高支持 23。
- 规则是全局的、不进存档；停用后重启游戏恢复原版。
- 多个 Mod 写同一个规则字段时，先加载的生效。
- `siege` 两项在挑战里不生效。
- **封顶**：倍率先乘上玩家选的「尸潮强度」，结果夹在伤害 0.5–1.5、血量与数量 0.75–1.5 之间。各档位的实际效果（档位数值取自游戏难度表 `Config_DifficultyParam`：弱 0.5 / 0.75，标准 1 / 1，强 1.25 / 1.25，极强 1.5 / 1.5）：

  | 玩家选的档位 | 乘 1.5 之后 | 实际效果 |
  |---|---|---|
  | 弱 | 0.75 / 1.125 | +50% |
  | 标准 | 1.5 / 1.5 | +50% |
  | 强 | 1.875 → 夹到 1.5 | 约 +20% |
  | 极强 | 2.25 → 夹到 1.5 | 没有变化 |

- 文件 UTF-8、严格 JSON。

## 方案

- **A 纯数据 Mod（采用）**：两个 JSON 文件，零代码、零依赖，官方规则口子直接覆盖需求。
- **B 数据 Mod + Lua 脚本（不采用）**：没有需要脚本做的事，还多一层接口依赖。
- **C BepInEx 插件（排除）**：能突破官方封顶，但不是官方格式，不能当官方工坊 Mod 发布；用户已选官方格式。

## 定稿

| 规则字段 | 值 | 官方缺省 | 效果 |
|---|---|---|---|
| `siege.attackScale` | 1.5 | 1 | 尸潮丧尸伤害 ×1.5（封顶见上表） |
| `siege.hpCountScale` | 1.5 | 1 | 尸潮丧尸血量、数量 ×1.5（封顶见上表） |

只写这两个字段，其余不写（保持官方值，不与别的 Mod 抢字段）。

**身份**（版本号除外均为助手拟定，发布前可改）

| 字段 | 值 | 说明 |
|---|---|---|
| `id` | `com.local.survivallog.overclock_hardcore` | 沿用套件 GUID 命名空间；发布后不可改 |
| `version` | `1.0.0` | 用户指定 |
| `name` | zh「难度超频包·硬核版」/ en `Difficulty Overclock: Hardcore` | 沿用官方征集的名称 |
| `author` | `Night` | |
| `tags` | `["Difficulty"]` | 官方 7 个标签里唯一贴切的 |
| `format` | `23` | |

不写 `api`、`permissions`、`workshopItem`（后者发布后再填条目 ID）、`$schema`。

**项目与文件位置**（用户要求：新 mod 单独建项目）

```
E:\Game\Mod\survivallog-mods\DifficultyOverclock\     新项目，独立 git 仓（分支 main）
  mods\Hardcore\mod.json                              Mod 本体
  mods\Hardcore\data\rules.json
  docs\superpowers\specs | plans\                     设计与计划
  tools\validate.ps1                                  官方校验脚本
```

- `mods\` 是官方 `-modpath` 目录，里面只放 Mod 文件夹。现在只有 `Hardcore\`。
- `mods\Hardcore\` 里只放 Mod 本体：整个目录会上传工坊。
- 游戏目录 `Mods\difficulty_overclock_hardcore\` 是**部署副本**（用户要求部署进游戏测试），内容与 `mods\Hardcore\` 逐字节相同。官方规则是同 id 只加载排在前面的那份，游戏 `Mods\` 里的副本会盖过 `-modpath` 和工坊订阅版，所以校验以部署副本为准。
- 工坊发布物料（`item.vdf`、预览图）以后按 `_workshop\<条目>\` 的现有约定放，`contentfolder` 指向 `mods\Hardcore`。

**简介文案**（助手拟定；守则：纯文本、不超过 1000 字、不含联系方式、不冒充官方）

zh：

```
把尸潮顶到官方规则允许的最强一端，给嫌原版不够难的玩家。
改了一条游戏规则。尸潮：丧尸的伤害、血量和数量各 +50%（挑战里不生效）。
这个倍率乘在你开局选的「尸潮强度」上，结果不超过官方最强一档：选「标准」正好 +50%，选「强」实际约 +20%，选「极强」已经是上限，没有变化。
规则是全局的，不进存档；停用本 Mod 并重启游戏即恢复原版。与其它 Mod 改了同一个规则字段时，排在前的生效。
玩家自制，与游戏官方无关。
```

en：

```
Pushes zombie hordes to the hardest end the official rules allow, for players who find the vanilla game too easy.
Changes one game rule. Zombie hordes: zombie damage, health and count +50% each (no effect in challenges).
The multiplier stacks on the Zombie Horde Intensity you picked at the start of the game, and the result never goes beyond the strongest official level: exactly +50% on the standard setting, about +20% one step above it, and no change on the highest setting, which is already the cap.
The rule is global and not stored in saves; disable this mod and restart the game to return to vanilla. If another mod changes the same rule field, the one loaded first wins.
Fan-made, not affiliated with the game's developers.
```

## 验证

前提：游戏已关闭（用户的单实例红线），Steam 在运行。

由 `tools\validate.ps1` 执行（ASCII 的 PowerShell 脚本，可重复跑）：

1. `SurvivalLog.exe` 在运行就退出（`5`），不启动游戏。
2. 游戏目录临时放 `steam_appid.txt`，内容只有 `4164790`；无论成败，结束后删除（脚本运行前就有的不删，并提示一句）。
3. 带 `-Deployed` 时校验游戏 `Mods\` 里的部署副本；不带时校验项目里 `-modpath` 目录下的 `mods\Hardcore\`（前提是游戏 `Mods\` 里没有同 id 的副本）。
4. 脚本退出码即游戏的退出码；8 分钟没退出就结束自己启动的游戏进程并报超时（`3`）；启动游戏失败报 `6`。

通过标准：退出码 `0`；`Mods\mod_report.txt` 里该 Mod 为 `loaded`、`Problems` 为 0，改动的规则只有尸潮一块。

## 未确认项

- 尸潮倍率在无尽模式、休闲档是否同样生效，手册未写明；简介里不作承诺。
- 不做实机进档测试：是否生效以官方校验报告为准，实际手感留给用户。
