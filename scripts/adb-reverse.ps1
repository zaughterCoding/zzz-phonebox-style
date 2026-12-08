# Map the phone's 127.0.0.1:<port> to this PC's bridge over USB, and keep it mapped when the phone reconnects.
#   powershell -ExecutionPolicy Bypass -File scripts\adb-reverse.ps1            # once
#   powershell -ExecutionPolicy Bypass -File scripts\adb-reverse.ps1 -Watch     # keep watching
# PhoneBox only removes its own rule (tcp:8765), so this one stays.
param([int]$Port = 37280, [switch]$Watch, [string]$Adb = "adb")
function Set-Reverse {
  $devices = & $Adb devices | Select-String "\tdevice$" | ForEach-Object { ($_ -split "\t")[0] }
  foreach ($d in $devices) {
    $list = & $Adb -s $d reverse --list
    if (-not ($list -match "tcp:$Port\s+tcp:$Port")) {
      & $Adb -s $d reverse "tcp:$Port" "tcp:$Port" | Out-Null
      Write-Host "$(Get-Date -Format HH:mm:ss) $d -> tcp:$Port"
    }
  }
  if (-not $devices) { Write-Host "$(Get-Date -Format HH:mm:ss) no phone over USB" }
}
Set-Reverse
while ($Watch) { Start-Sleep -Seconds 5; Set-Reverse }
