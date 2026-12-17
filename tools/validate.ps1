param(
  [string]$GameDir = 'E:\SteamLibrary\steamapps\common\Survival Log',
  [string]$ModParent = 'E:\Game\Mod\survivallog-workshop-mods\mods',
  [string]$ModFolder = 'difficulty_overclock_hardcore',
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
