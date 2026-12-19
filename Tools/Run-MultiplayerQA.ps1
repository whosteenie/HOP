[CmdletBinding()]
param(
    [ValidateSet('Network','Handoff','PlayMode')]
    [string]$Suite = 'Network',
    [ValidateRange(1,100)][int]$Runs = 1,
    [ValidateRange(60,3600)][int]$TimeoutSeconds = 600,
    [string]$UnityPath = $env:UNITY_EDITOR_PATH
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$version = ((Get-Content -LiteralPath "$root\ProjectSettings\ProjectVersion.txt" -First 1) -split ' ')[1]
if (!$UnityPath) {
    $UnityPath = @(
        "E:\Programs\Unity Hub Editor\$version\Editor\Unity.exe"
        "$env:ProgramFiles\Unity\Hub\Editor\$version\Editor\Unity.exe"
    ) | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
}
if (!$UnityPath -or !(Test-Path -LiteralPath $UnityPath -PathType Leaf)) {
    throw "Pass -UnityPath pointing to Unity $version"
}
$UnityPath = (Resolve-Path -LiteralPath $UnityPath).Path
$installed = (Get-Item -LiteralPath $UnityPath).VersionInfo.ProductVersion
if ($installed -notlike "$version*") { throw "Expected Unity $version, found $installed" }

function Assert-HopEditorClosed {
    if (Get-Process -Name Unity -ErrorAction SilentlyContinue) {
        throw 'Close the Unity editor and MPPM clones before running headless tests.'
    }
}

function Get-HopProfileHashes {
    $dir = Join-Path $env:USERPROFILE 'AppData\LocalLow\whostudios\HOP'
    foreach ($name in 'settings.json','settings.bak.json','progression.json','hop.savekey') {
        $file = Join-Path $dir $name
        if (Test-Path -LiteralPath $file) { "$name $((Get-FileHash -LiteralPath $file).Hash)" }
        else { "$name missing" }
    }
}

Assert-HopEditorClosed
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
$dir = Join-Path $root "Logs\MultiplayerQA\$stamp-$PID"
New-Item -ItemType Directory -Path $dir | Out-Null
Write-Host "HOP $Suite reports in $dir"
$scene = Join-Path $root 'Library\LastSceneManagerSetup.txt'
if (Test-Path -LiteralPath $scene) { Copy-Item -LiteralPath $scene -Destination "$dir\scene-before.txt" }
$settings = Join-Path $root 'ProjectSettings\ProjectSettings.asset'
$settingsCopy = Join-Path $dir 'settings-before.asset'
Copy-Item -LiteralPath $settings -Destination $settingsCopy
$before = Get-HopProfileHashes
$handoff = 'Tests.PlayMode.MatchHandoffTests'
$network = 'Tests.PlayMode.NetworkingSmokeTests'
$filter = switch ($Suite) {
    'Handoff' { "-testFilter $handoff" }
    'Network' { "-testFilter $handoff;$network" }
    'PlayMode' { '' }
}
$results = @()
for ($i=1; $i -le $Runs; $i++) {
    Assert-HopEditorClosed
    $log = "$dir\run-$i.log"
    $xml = "$dir\run-$i.xml"
    $arguments = '-batchmode -nographics -job-worker-count 2 -projectPath "{0}" -runTests -testPlatform PlayMode {1} -logFile "{2}" -testResults "{3}"' -f $root,$filter,$log,$xml
    $watch = [Diagnostics.Stopwatch]::StartNew()
    $peak = 0
    Write-Host "Run $i of $Runs"
    $proc = Start-Process -FilePath $UnityPath -ArgumentList $arguments -WorkingDirectory $root -WindowStyle Hidden -PassThru
    try {
        while (!$proc.WaitForExit(500)) {
            $proc.Refresh()
            if ($proc.HasExited) { break }
            $peak = [Math]::Max([long]$peak, [long]$proc.WorkingSet64)
            if ($watch.Elapsed.TotalSeconds -ge $TimeoutSeconds) {
                $proc.Kill()
                $proc.WaitForExit()
                throw "Unity exceeded $TimeoutSeconds seconds. See $log"
            }
        }
    } finally {
        $watch.Stop()
        if ($proc.HasExited) {
            # Import workers may take a few seconds to exit after the editor.
            $limit = [DateTime]::UtcNow.AddSeconds(45)
            while ((Get-Process -Name Unity -ErrorAction SilentlyContinue) -and [DateTime]::UtcNow -lt $limit) {
                Start-Sleep -Milliseconds 300
            }
            Assert-HopEditorClosed
            if (Test-Path "$dir\scene-before.txt") {
                Copy-Item -LiteralPath "$dir\scene-before.txt" -Destination $scene -Force
            }
            # Unity can reserialize PlayerSettings in binary during headless runs.
            if ((Get-FileHash -LiteralPath $settings).Hash -ne (Get-FileHash -LiteralPath $settingsCopy).Hash) {
                Copy-Item -LiteralPath $settings -Destination "$dir\run-$i-generated.asset"
                Copy-Item -LiteralPath $settingsCopy -Destination $settings -Force
            }
        }
        if (Compare-Object $before (Get-HopProfileHashes)) { throw "HOP profile changed. Aborting. See $log" }
    }

    if (!(Test-Path -LiteralPath $xml)) { throw "No NUnit report. Unity exited $($proc.ExitCode). See $log" }
    $report = [xml](Get-Content -LiteralPath $xml -Raw)
    $cases = @($report.SelectNodes('//test-case'))
    $failures = @($cases | Where-Object { $_.result -ne 'Passed' })
    $missing = @()
    foreach ($method in 'HandoffBeforeExit','ExitBeforeHandoff') {
        if (!($cases | Where-Object { $_.classname -eq $handoff -and $_.methodname -eq $method })) { $missing += $method }
    }
    if ($Suite -ne 'Handoff' -and !($cases | Where-Object { $_.methodname -eq 'PlayerState_ReplicatesTeamMagazineAndReloadAcrossAuthorityReaders' })) {
        $missing += 'PlayerState replication'
    }
    $passed = $proc.ExitCode -eq 0 -and $report.'test-run'.result -eq 'Passed' -and
        !$missing.Count -and !$failures.Count -and $cases.Count -gt 0
    $row = [pscustomobject]@{
        run = $i
        success = $passed
        seconds = [Math]::Round($watch.Elapsed.TotalSeconds,1)
        editorPeakMiB = [Math]::Ceiling($peak / 1MB)
        passed = $report.'test-run'.passed
        missing = $missing
        failures = @($failures | ForEach-Object { $_.fullname })
        xml = $xml
        log = $log
    }
    $results += $row
    ConvertTo-Json -InputObject $results -Depth 4 | Set-Content -LiteralPath "$dir\summary.json" -Encoding UTF8
    Write-Host "$($row.passed)/$($cases.Count) passed in $($row.seconds)s. Editor peak $($row.editorPeakMiB) MiB."
    foreach ($case in $failures) { Write-Host "$($case.fullname) $($case.failure.message.InnerText)" }
    if (!$passed) { throw "Run $i failed. Missing tests [$missing]. See $xml and $log" }
}
