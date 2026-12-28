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

# --- The title screen click ---
# click.exe runs as administrator, so it lives in Program Files, where only an
# administrator can change it. It's compiled here from click.cs, using the
# compiler that comes with Windows.
$folder = Join-Path $env:ProgramFiles "MyLameCloudGaming"
$click = Join-Path $folder "click.exe"
$compiler = Join-Path $env:WINDIR "Microsoft.NET\Framework64\v4.0.30319\csc.exe"

New-Item $folder -ItemType Directory -Force | Out-Null
& $compiler /nologo /target:winexe "/out:$click" (Join-Path $PSScriptRoot "click.cs")
if ($LASTEXITCODE -ne 0) { throw "Could not compile click.cs" }

$a = New-ScheduledTaskAction -Execute $click
$s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 1)
Register-ScheduledTask -TaskName "GenshinClick" -Action $a -Principal $p -Settings $s -Force
