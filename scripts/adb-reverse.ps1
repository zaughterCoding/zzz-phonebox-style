# Map the phone's 127.0.0.1:<port> to this PC's bridge over USB, and keep it mapped when the phone reconnects.
#   powershell -ExecutionPolicy Bypass -File scripts\adb-reverse.ps1            # once
#   powershell -ExecutionPolicy Bypass -File scripts\adb-reverse.ps1 -Watch     # keep watching
# PhoneBox only removes its own rule (tcp:8765), so this one stays.
param([int]$Port = 37280, [switch]$Watch, [string]$Adb = "adb")
function Resolve-Adb([string]$Name) {
  if ($Name -ne "adb") { return $Name }
  $cmd = Get-Command $Name -ErrorAction SilentlyContinue
  if ($cmd) { return $cmd.Source }
  foreach ($proc in (Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.Name -match '^(adb|PhoneBox)' -and $_.Path })) {
    if ($proc.Name -eq 'adb') { return $proc.Path }
    $cand = Join-Path (Split-Path $proc.Path) "platform-tools\adb.exe"
    if (Test-Path $cand) { return $cand }
  }
  foreach ($cand in @(
    "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe",
    "$env:USERPROFILE\scoop\shims\adb.exe"
  )) {
    if (Test-Path $cand) { return $cand }
  }
  throw "adb.exe not found on PATH or alongside a running PhoneBoxAgent. Pass -Adb <path\to\adb.exe>."
}
$AdbBin = Resolve-Adb $Adb
function Set-Reverse {
  $devices = & $AdbBin devices | Select-String "\tdevice$" | ForEach-Object { ($_ -split "\t")[0] }
  foreach ($d in $devices) {
    $list = & $AdbBin -s $d reverse --list
    if (-not ($list -match "tcp:$Port\s+tcp:$Port")) {
      & $AdbBin -s $d reverse "tcp:$Port" "tcp:$Port" | Out-Null
      Write-Host "$(Get-Date -Format HH:mm:ss) $d -> tcp:$Port"
    }
  }
  if (-not $devices) { Write-Host "$(Get-Date -Format HH:mm:ss) no phone over USB" }
}
Set-Reverse
while ($Watch) { Start-Sleep -Seconds 5; Set-Reverse }
