# 难度超频包·硬核版 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 一个官方格式的纯数据 Mod，只把尸潮规则顶到官方允许的最强一端，并通过游戏自带的 `-validate-mods` 严格校验。

**Architecture:** 游戏原生 Mod 包（format 23），只有 `mod.json` 和 `data/rules.json`，无脚本、无资源、不依赖 BepInEx。规则是静态数据，游戏启动时读一次；是否生效以官方校验报告为准，不做实机进档测试。

**Tech Stack:** Survival Log 1.2.24330 原生 Mod 格式（format 23）；校验用游戏自带的 `-validate-mods` 和一个 ASCII 的 PowerShell 脚本。

**Spec:** `docs/superpowers/specs/2026-12-16-overclock-hardcore-design.md`（2026-12-17 改范围：只改尸潮；版本号 `1.0.0` 由用户指定）

## Global Constraints

- 路径：项目 `E:\Game\Mod\survivallog-mods\DifficultyOverclock\`，独立 git 仓（分支 `main`）；Mod 本体在 `mods\Hardcore\`；`-modpath` 目录是 `mods\`，里面只放 Mod 文件夹。游戏 `E:\SteamLibrary\steamapps\common\Survival Log\`；部署副本在游戏 `Mods\difficulty_overclock_hardcore\`。官方手册在该游戏 `Mods\_Guide\ModFormatGuide_zh.md`（§4 mod.json、§12 规则、§13 校验）。
- 本 Mod 的文件不放进套件根目录的共享目录（`_workshop\` 等），用户要求单独建项目。
- `mods\Hardcore\` 里只能有 `mod.json` 和 `data\rules.json`：整个目录会上传工坊。
- 规则取值固定，只写这两个字段：`siege.attackScale = 1.5`、`siege.hpCountScale = 1.5`。不写零星丧尸、宠物（用户 2026-12-17 明确不要）。
- 身份固定：`format: 23`；`id: com.local.survivallog.overclock_hardcore`（发布后不可改）；`version: "1.0.0"`；`name` zh「难度超频包·硬核版」、en `Difficulty Overclock: Hardcore`；`author: "Night"`；`tags: ["Difficulty"]`。`mod.json` 只有这七个字段，不写 `api`、`permissions`、`workshopItem`、`$schema`。
- 文件 UTF-8 无 BOM、严格 JSON。
- 简介是游戏内文本：纯文本、不超过 1000 字、不含联系方式和推广、不冒充官方；必须写明官方封顶（玩家选「极强」时没有变化）和「挑战里不生效」；文案以 spec 为准。
- 游戏单实例红线：`SurvivalLog.exe` 在运行时不启动游戏、不等待、不结束进程，停下报告。
- `steam_appid.txt` 只在校验期间存在，校验后必须删除。
- 代码：没有明确要求就不写注释、不写测试。
- 提交：只在用户指示时提交，格式 `<type>：<描述>`；不建 GitHub 远端仓。
- 发布（`item.vdf`、预览图、SteamCMD 上传、填 `workshopItem`）不在本计划内，须用户明确要求。
- 写文件前先读 `karpathy-guidelines` skill 全文。

## Review Focus

spec 隐含、但没有单独步骤去验的五种情况。每条已归到对应任务。

1. **JSON 带 BOM** → 文件算损坏，整个 Mod 不加载。→ Task 1 Step 4
2. **校验时游戏正开着** → 绝不能启动第二个实例。→ Task 2 Step 2
3. **`steam_appid.txt` 残留在游戏目录** → 用户直接运行 exe 时不再经 Steam 拉起，BepInEx 插件会哑火。→ Task 2 Step 4、Step 6
4. **玩家已选「极强」难度，或在挑战里** → 尸潮规则不加码或不生效，简介不能暗示更多。→ Task 1 Step 4
5. **游戏 `Mods\` 里有同 id 的部署副本** → 它会盖过 `-modpath` 那份，校验必须对着部署副本跑，否则验不到玩家实际加载的文件。→ Task 2 Step 3

---

### Task 1: Mod 文件

**Files:**
- Modify: `mods/Hardcore/mod.json`
- Modify: `mods/Hardcore/data/rules.json`

**Interfaces:**
- Produces: 可被游戏加载的 Mod 文件夹 `mods\Hardcore\`，供 Task 2 校验、部署。

- [ ] **Step 1: 先跑静态检查，确认失败**

Run（Step 4 用同一条命令）：

```bash
python -I -X utf8 - "E:/Game/Mod/survivallog-mods/DifficultyOverclock/mods/Hardcore" <<'PYEOF'
import json, pathlib, sys
root = pathlib.Path(sys.argv[1])
files = sorted(p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file())
assert files == ['data/rules.json', 'mod.json'], files
bom = bytes([0xEF, 0xBB, 0xBF])
for rel in files:
    raw = (root / rel).read_bytes()
    assert not raw.startswith(bom), rel + ' has BOM'
    json.loads(raw.decode('utf-8'))
floats = []
rules = json.loads((root / 'data/rules.json').read_text(encoding='utf-8'),
                   parse_float=lambda s: floats.append(s) or float(s))
assert rules == {'rules': {'siege': {'attackScale': 1.5, 'hpCountScale': 1.5}}}, rules
assert floats == ['1.5', '1.5'], floats
m = json.loads((root / 'mod.json').read_text(encoding='utf-8'))
assert sorted(m) == ['author', 'description', 'format', 'id', 'name', 'tags', 'version'], sorted(m)
assert (m['format'], m['id'], m['version'], m['author'], m['tags']) == (
    23, 'com.local.survivallog.overclock_hardcore', '1.0.0', 'Night', ['Difficulty']), m
assert m['name'] == {'zh': '难度超频包·硬核版', 'en': 'Difficulty Overclock: Hardcore'}, m['name']
d = m['description']
for lang in ('zh', 'en'):
    assert 0 < len(d[lang]) <= 1000, (lang, len(d[lang]))
for must in ('挑战里不生效', '+50%', '不超过官方最强一档', '没有变化'):
    assert must in d['zh'], must
for must in ('no effect in challenges', '+50%', 'strongest official level', 'no change'):
    assert must in d['en'], must
for gone in ('零星丧尸', '宠物'):
    assert gone not in d['zh'], gone
for gone in ('stray', 'pet', 'run away'):
    assert gone not in d['en'].lower(), gone
print('STATIC_OK')
PYEOF
```

Expected: 非零退出，`AssertionError` 指向 `{'rules': {'zombie': …`（文件还是改范围前的内容）

- [ ] **Step 2: 改 `mods/Hardcore/data/rules.json`**

```json
{
  "rules": {
    "siege": { "attackScale": 1.5, "hpCountScale": 1.5 }
  }
}
```

- [ ] **Step 3: 改 `mods/Hardcore/mod.json`**

```json
{
  "format": 23,
  "id": "com.local.survivallog.overclock_hardcore",
  "version": "1.0.0",
  "name": { "zh": "难度超频包·硬核版", "en": "Difficulty Overclock: Hardcore" },
  "author": "Night",
  "description": {
    "zh": "把尸潮顶到官方规则允许的最强一端，给嫌原版不够难的玩家。\n改了一条游戏规则。尸潮：丧尸的伤害、血量和数量各 +50%（挑战里不生效）。\n这个倍率乘在你开局选的「尸潮强度」上，结果不超过官方最强一档：选「标准」正好 +50%，选「强」实际约 +20%，选「极强」已经是上限，没有变化。\n规则是全局的，不进存档；停用本 Mod 并重启游戏即恢复原版。与其它 Mod 改了同一个规则字段时，排在前的生效。\n玩家自制，与游戏官方无关。",
    "en": "Pushes zombie hordes to the hardest end the official rules allow, for players who find the vanilla game too easy.\nChanges one game rule. Zombie hordes: zombie damage, health and count +50% each (no effect in challenges).\nThe multiplier stacks on the Zombie Horde Intensity you picked at the start of the game, and the result never goes beyond the strongest official level: exactly +50% on the standard setting, about +20% one step above it, and no change on the highest setting, which is already the cap.\nThe rule is global and not stored in saves; disable this mod and restart the game to return to vanilla. If another mod changes the same rule field, the one loaded first wins.\nFan-made, not affiliated with the game's developers."
  },
  "tags": ["Difficulty"]
}
```

- [ ] **Step 4: 再跑静态检查**

Run: Step 1 的命令。

Expected: 末行 `STATIC_OK`。Review Focus 1、4、5（原第 5 条）在命令里一起验：无 BOM、简介写明封顶和「挑战里不生效」、不再提零星丧尸和宠物、`mods\Hardcore\` 只有两个文件。

### Task 2: 校验脚本、部署、官方校验

游戏开着时 Step 3 起做不了：停下报告用户，不等待。

**Files:**
- Modify: `tools/validate.ps1`
- Deploy: `<游戏>\Mods\difficulty_overclock_hardcore\mod.json`、`data\rules.json`（`mods\Hardcore\` 的逐字节副本）
- Temporary: `<游戏>\steam_appid.txt`（只在脚本运行期间存在）
- Generated（游戏写的）: `<游戏>\Mods\mod_report.txt`、`<游戏>\Mods\mod_report.json`

**Interfaces:**
- Consumes: Task 1 的 `mods\Hardcore\`
- Produces: `tools\validate.ps1`。退出码：`0` 通过；`1` Mod 整个没加载；`2` 没法校验（Steam 没开等）；`3` 超时；`4` 有单条问题；`5` 游戏在运行，脚本没启动游戏；`6` 启动游戏失败。参数 `-Deployed`：校验游戏 `Mods\` 里的部署副本，而不是 `-modpath` 那份。

- [ ] **Step 1: 改 `tools\validate.ps1`**（纯 ASCII）

```powershell
param(
  [string]$GameDir = 'E:\SteamLibrary\steamapps\common\Survival Log',
  [string]$ModParent = 'E:\Game\Mod\survivallog-mods\DifficultyOverclock\mods',
  [string]$ModFolder = 'Hardcore',
  [switch]$Deployed
)
$ErrorActionPreference = 'Stop'
if (Get-Process -Name 'SurvivalLog' -ErrorAction SilentlyContinue) {
  Write-Output 'BLOCKED: SurvivalLog.exe is running. Close the game first.'
  exit 5
}
if ($Deployed) {
  $argList = @('-validate-mods', '-validate-mods-strict', '-validate-mods=difficulty_overclock_hardcore')
}
else {
  $ModParent = $ModParent.TrimEnd('\')
  $argList = @('-validate-mods', '-validate-mods-strict', '-modpath', ('"{0}"' -f $ModParent), ('-validate-mods={0}' -f $ModFolder))
}
$appid = Join-Path $GameDir 'steam_appid.txt'
$created = -not (Test-Path -LiteralPath $appid)
if (-not $created) { Write-Output 'NOTE: steam_appid.txt already existed before this run; it is left in place.' }
try {
  if ($created) { [System.IO.File]::WriteAllText($appid, '4164790') }
  try {
    $p = Start-Process -FilePath (Join-Path $GameDir 'SurvivalLog.exe') -ArgumentList $argList -WorkingDirectory $GameDir -PassThru
  } catch {
    Write-Output ('LAUNCH_FAILED: ' + $_.Exception.Message)
    exit 6
  }
  $null = $p.Handle
  if (-not $p.WaitForExit(480000)) { $p.Kill(); $null = $p.WaitForExit(5000); Write-Output 'TIMEOUT: game did not exit in 8 minutes.'; exit 3 }
  Write-Output ('VALIDATE_EXIT=' + $p.ExitCode)
  exit $p.ExitCode
}
finally {
  if ($created -and (Test-Path -LiteralPath $appid)) { Remove-Item -LiteralPath $appid -Force }
}
```

- [ ] **Step 2: 游戏开着时运行，确认它拒绝启动**

Run:

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File "E:\Game\Mod\survivallog-mods\DifficultyOverclock\tools\validate.ps1" -Deployed; echo "exit=$?"
```

Expected: `BLOCKED: SurvivalLog.exe is running. Close the game first.`、`exit=5`（Review Focus 2）。游戏没开时跳过这步。

- [ ] **Step 3: 更新部署副本，校验它**

Run:

```bash
SRC="E:/Game/Mod/survivallog-mods/DifficultyOverclock/mods/Hardcore"; DST="E:/SteamLibrary/steamapps/common/Survival Log/Mods/difficulty_overclock_hardcore"
cp "$SRC/mod.json" "$DST/mod.json" && cp "$SRC/data/rules.json" "$DST/data/rules.json" && cmp "$SRC/mod.json" "$DST/mod.json" && cmp "$SRC/data/rules.json" "$DST/data/rules.json" && echo "deployed copy identical"
powershell -NoProfile -ExecutionPolicy Bypass -File "E:\Game\Mod\survivallog-mods\DifficultyOverclock\tools\validate.ps1" -Deployed; echo "exit=$?"
```

（Bash 超时设 600000 ms。会正常启动一次游戏：带 BepInEx 和已装插件，读完 Mod、写完报告后自动退出，不进主菜单；用户在 ModCenter 里排的待办照常执行。）

Expected: `deployed copy identical`、`VALIDATE_EXIT=0`、`exit=0`（Review Focus 5）。其它非 0：按退出码看 `mod_report.txt` 里该 Mod 的原因，改完重跑；修不了就停下报告。

- [ ] **Step 4: 确认 `steam_appid.txt` 已删除**

Run:

```bash
ls "E:/SteamLibrary/steamapps/common/Survival Log/steam_appid.txt" 2>&1
```

Expected: `No such file or directory`（Review Focus 3）

- [ ] **Step 5: 读报告**

Run:

```bash
python -I -X utf8 -c "
import json,sys
d=json.load(open(sys.argv[1],encoding='utf-8'))
me=[m for m in d['mods'] if m['id']=='com.local.survivallog.overclock_hardcore']
assert len(me)==1,[m['id'] for m in d['mods']]
m=me[0]
print('status',m['status'],'| problems',m['problems'],'| resourceProblems',m['resourceProblems'],'| format',m['format'],'| version',m['version'],'| folder',m['folder'],'| source',m['source'])
print('issues:',m['issues'])
" "E:/SteamLibrary/steamapps/common/Survival Log/Mods/mod_report.json"
python -I -X utf8 -c "
import sys
t=open(sys.argv[1],encoding='utf-8').read()
i=t.find('difficulty_overclock_hardcore')
print(t[max(0,i-200):i+1500])
" "E:/SteamLibrary/steamapps/common/Survival Log/Mods/mod_report.txt"
```

Expected: `status loaded | problems 0 | resourceProblems 0 | format 23 | version 1.0.0`、`issues: []`；文本报告里 `rule fields 2 (changes game rules: siege)`，没有任何问题条目。向用户汇报时贴出这一行的原文。

- [ ] **Step 6: 用假的游戏目录验脚本的清理和提示分支**

用一个没有 `SurvivalLog.exe` 的空目录当 `-GameDir`，脚本会启动失败（`6`），但能验证 `steam_appid.txt` 的创建、清理和提示三条路径。

Run:

```bash
T="$(mktemp -d)"; W="$(cygpath -w "$T")"
powershell -NoProfile -ExecutionPolicy Bypass -File "E:\Game\Mod\survivallog-mods\DifficultyOverclock\tools\validate.ps1" -Deployed -GameDir "$W"; echo "exit=$?"; echo "left in temp dir: [$(ls -A "$T")]"
printf '4164790' > "$T/steam_appid.txt"
powershell -NoProfile -ExecutionPolicy Bypass -File "E:\Game\Mod\survivallog-mods\DifficultyOverclock\tools\validate.ps1" -Deployed -GameDir "$W"; echo "exit=$?"; echo "left in temp dir: [$(ls -A "$T")]"
rm -rf "$T"
```

Expected: 第一次 `LAUNCH_FAILED: …`、`exit=6`、`left in temp dir: []`（自己建的文件已删）；第二次 `NOTE: steam_appid.txt already existed …`、`LAUNCH_FAILED: …`、`exit=6`、`left in temp dir: [steam_appid.txt]`（别人建的文件不动）。
