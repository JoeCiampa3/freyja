<#
.SYNOPSIS
Registers a Windows Task Scheduler task that runs `fy test --all` every night in the clone this script sits in
(test economy brief 1, T7).

.DESCRIPTION
`fy test --all` is the ground truth for the traced records: it runs every test file fresh, rewrites every record,
writes .fy-cache/last-all.json, and prints TRACE HOLE for a test whose record held but which now fails. The task runs
it with the clone's own .venv and writes everything it prints to .fy-cache/nightly.log, replacing the previous night's.

Joe runs this once per machine, from any directory:

    powershell -ExecutionPolicy Bypass -File tools\testkit\register-nightly.ps1 [-At HH:mm] [-TaskName NAME]

It registers the task for the current user, to run only while that user is logged on, and replaces a task of the
same name. Remove it with Unregister-ScheduledTask -TaskName NAME. Claude Code never runs this script.

.PARAMETER At
The time of day, 24-hour HH:mm. Default 02:30.

.PARAMETER TaskName
Default "freyja fy test --all (<the clone's folder name>)", so two clones on one machine get two tasks.
#>
param(
    [string]$At = "02:30",
    [string]$TaskName = ""
)

$ErrorActionPreference = "Stop"

$time = [datetime]::ParseExact($At, "HH:mm", [System.Globalization.CultureInfo]::InvariantCulture)
$repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$python = Join-Path $repo ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "no .venv in $repo; create it (python -m venv .venv, then pip install -r requirements.txt) and run this again"
}
$cache = Join-Path $repo ".fy-cache"
New-Item -ItemType Directory -Force -Path $cache | Out-Null
$log = Join-Path $cache "nightly.log"
if (-not $TaskName) {
    $TaskName = "freyja fy test --all (" + (Split-Path $repo -Leaf) + ")"
}

# cmd /c with the whole command in outer quotes, so paths with spaces survive; -X utf8 so a non-ASCII test id cannot
# fail the write to the log.
$command = "/c `"`"$python`" -X utf8 tools\fy test --all > `"$log`" 2>&1`""
$action = New-ScheduledTaskAction -Execute "cmd.exe" -Argument $command -WorkingDirectory $repo
$trigger = New-ScheduledTaskTrigger -Daily -At $time
# StartWhenAvailable: a night the machine was off runs at the next start. The whole suite took 3335 s on 6 logical CPUs
# (memo 87, T0); four hours leaves room for a slower night.
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 4) -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings -Force `
    -Description "fy test --all in $repo; output in .fy-cache\nightly.log (tools\testkit\register-nightly.ps1)" | Out-Null

Write-Output "registered '$TaskName': daily at $($time.ToString('HH:mm')), fy test --all in $repo, output in $log"
