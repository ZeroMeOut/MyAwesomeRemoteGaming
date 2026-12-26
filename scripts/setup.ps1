#Requires -RunAsAdministrator
param(
    [Parameter(Mandatory)]
    [string]$GamePath
)

if (!(Test-Path $GamePath -PathType Leaf)) {
    throw "Game not found: $GamePath"
}

$a = New-ScheduledTaskAction -Execute $GamePath -Argument "-screen-width 1280 -screen-height 720 -screen-fullscreen 0" -WorkingDirectory (Split-Path $GamePath)
$p = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Highest
$s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero)
Register-ScheduledTask -TaskName "Genshin720" -Action $a -Principal $p -Settings $s -Force
