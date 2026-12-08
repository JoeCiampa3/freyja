<#
.SYNOPSIS
The PC idle gate (agent team brief 2, T6): waits until the machine is idle enough for a heavy job, or gives up.

.DESCRIPTION
Every Remote Control job prompt on Joe's PC runs this first and starts its heavy work only on exit 0. Each check samples total CPU with
Get-Counter (one sample a second, averaged over SampleSeconds) and looks for a running `fy test --all` (a process whose command line holds
`fy` ... `test` ... `--all`, or the nightly task that tools\testkit\register-nightly.ps1 registers, in the Running state). If the CPU average is
above Threshold percent or the nightly is running, it sleeps IntervalMinutes and checks again; after LimitHours it exits 1. Joe asked for the
same check by hand on 2026-12-08.

Run from any directory, in Windows PowerShell or pwsh:

    powershell -ExecutionPolicy Bypass -File tools\agents\wait-idle.ps1 [-Threshold 25] [-IntervalMinutes 5] [-LimitHours 3] [-SampleSeconds 30]

It uses Windows' own counters and CIM (no dependency) and names no absolute path: the clone is found from $PSScriptRoot. It writes nothing.
The counter path is the English one; on a Windows installed in another language Get-Counter fails and the script exits 2, saying so.

.OUTPUTS
One line per check: the CPU average, whether fy test --all is running, and the verdict. Exit 0 idle, 1 gave up, 2 could not measure.
#>
param(
    [double]$Threshold = 25,
    [int]$IntervalMinutes = 5,
    [double]$LimitHours = 3,
    [int]$SampleSeconds = 30
)

$ErrorActionPreference = "Stop"
$repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$clone = Split-Path $repo -Leaf

function Get-CpuAverage {
    $samples = Get-Counter -Counter "\Processor(_Total)\% Processor Time" -SampleInterval 1 -MaxSamples $SampleSeconds
    $values = $samples.CounterSamples | ForEach-Object { $_.CookedValue }
    return [math]::Round(($values | Measure-Object -Average).Average, 1)
}

function Test-NightlyRunning {
    $procs = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -and $_.CommandLine -match "fy(\.cmd)?\b.*\btest\b.*--all" }
    if ($procs) { return $true }
    $tasks = Get-ScheduledTask -TaskName "freyja fy test --all*" -ErrorAction SilentlyContinue | Where-Object { $_.State -eq "Running" }
    return [bool]$tasks
}

$deadline = (Get-Date).AddHours($LimitHours)
while ($true) {
    try {
        $cpu = Get-CpuAverage
    } catch {
        Write-Output "wait-idle ($clone): could not read the CPU counter: $($_.Exception.Message)"
        exit 2
    }
    $nightly = Test-NightlyRunning
    if ($cpu -le $Threshold -and -not $nightly) {
        Write-Output "wait-idle ($clone): idle: CPU $cpu% over $SampleSeconds s (threshold $Threshold%), fy test --all not running"
        exit 0
    }
    $why = @()
    if ($cpu -gt $Threshold) { $why += "CPU $cpu% over $SampleSeconds s is above $Threshold%" }
    if ($nightly) { $why += "fy test --all is running" }
    if ((Get-Date).AddMinutes($IntervalMinutes) -gt $deadline) {
        Write-Output "wait-idle ($clone): busy ($($why -join '; ')); gave up after $LimitHours h"
        exit 1
    }
    Write-Output "wait-idle ($clone): busy ($($why -join '; ')); checking again in $IntervalMinutes min"
    Start-Sleep -Seconds ($IntervalMinutes * 60)
}
