param([int]$Port=8530,[int]$Seconds=600,[string]$Output='reports/verification/nextgen-stability.json')
$ErrorActionPreference='Stop'
if($Port -lt 1024 -or $Port -gt 65535 -or $Seconds -lt 10 -or $Seconds -gt 3600){throw 'Parametres invalides.'}
$taskHealth=Invoke-RestMethod "http://127.0.0.1:$Port/api/v1/health" -TimeoutSec 3
if($taskHealth.scope -ne 'P2-local-research' -or -not $taskHealth.pid){throw 'API P2 attendue avec PID verifiable.'}
$taskOwned=Get-CimInstance Win32_Process -Filter ('ProcessId='+$taskHealth.pid)
if($taskOwned.CommandLine -notmatch 'uvicorn dermascan.research_api:create_app'){throw 'Le port ne correspond pas au moteur P2.'}
$taskRows=New-Object 'System.Collections.Generic.List[object]'
$taskTimer=[Diagnostics.Stopwatch]::StartNew()
while($taskTimer.Elapsed.TotalSeconds -lt $Seconds){
    $taskWatch=[Diagnostics.Stopwatch]::StartNew()
    try { $taskResponse=Invoke-WebRequest "http://127.0.0.1:$Port/api/v1/catalogue?size=30&page=2" -UseBasicParsing -TimeoutSec 10; $taskStatus=[int]$taskResponse.StatusCode } catch { $taskStatus=0 }
    $taskProcess=Get-Process -Id $taskOwned.ProcessId
    $taskRows.Add(@{seconds=[math]::Round($taskTimer.Elapsed.TotalSeconds,2);latency_ms=[math]::Round($taskWatch.Elapsed.TotalMilliseconds,2);status=$taskStatus;working_set_bytes=$taskProcess.WorkingSet64;private_bytes=$taskProcess.PrivateMemorySize64;cpu_seconds=$taskProcess.TotalProcessorTime.TotalSeconds})
    Start-Sleep -Milliseconds 1000
}
$taskResult=@{duration_seconds=$taskTimer.Elapsed.TotalSeconds;samples=$taskRows;logical_processors=[Environment]::ProcessorCount;gpu_memory=$null;scope='One local API process, training metadata reads, no images or writes; observation does not prove absence of leaks.'}
$taskParent=Split-Path -Parent $Output
if($taskParent){New-Item -ItemType Directory -Force -Path $taskParent | Out-Null}
$taskResult | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $Output -Encoding UTF8
