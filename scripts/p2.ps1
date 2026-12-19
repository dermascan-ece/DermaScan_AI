param(
    [Parameter(Mandatory)][ValidateSet('Dashboard','Verify','Tests','Reports','Evaluate','Smoke')][string]$Action,
    [switch]$Full,
    [string]$Split='data/splits/v0.4.0/allhash_guard_unique',
    [string]$Package='data/packages/P3-v0.6.0-candidate',
    [string]$CalibrationPredictions,
    [string]$TestPredictions,
    [string]$Config,
    [string]$Output
)
$ErrorActionPreference='Stop'
$taskRoot=Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $taskRoot
$taskDataRoot=$taskRoot
$taskLocalConfig=Join-Path $taskRoot 'local_paths.json'
if (Test-Path -LiteralPath $taskLocalConfig) {
    $taskPaths=Get-Content -LiteralPath $taskLocalConfig -Raw | ConvertFrom-Json
    $taskDataRoot=[IO.Path]::GetFullPath($taskPaths.data_home)
    if (-not (Test-Path -LiteralPath (Join-Path $taskDataRoot 'data/unified/v0.5.0/unified_catalogue.parquet'))) { throw 'Racine des données locale introuvable. Corriger local_paths.json.' }
}
Set-Location -LiteralPath $taskDataRoot
$taskPython=Join-Path $taskRoot '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $taskPython)) { throw 'Exécuter .\scripts\setup.ps1 avant de lancer P2.' }
$env:PYTHONUTF8='1'
switch ($Action) {
    Dashboard { & $taskPython -m streamlit run (Join-Path $taskRoot 'dashboard/app.py') --server.address 127.0.0.1 --browser.gatherUsageStats false }
    Verify {
        $taskReport=if ($Full) { 'reports/v0.6.0/integrity.json' } else { 'reports/v0.6.0/integrity-fast.json' }
        $taskArgs=@('-m','dermascan.cli','data','verify-local','data/unified/v0.5.0/unified_catalogue.parquet','.', $Split,$Package,$taskReport)
        if ($Full) {
            $taskArgs+='--full'
            $taskArchive=Join-Path $env:USERPROFILE 'Downloads/raw.zip'
            if (Test-Path -LiteralPath $taskArchive) { $taskArgs+=@('--archive',$taskArchive) }
        }
        & $taskPython @taskArgs
    }
    Tests { & $taskPython -m pytest (Join-Path $taskRoot 'tests/p2') (Join-Path $taskRoot 'tests/real') --cov=dermascan --cov-report=term-missing }
    Reports { & $taskPython (Join-Path $taskRoot 'scripts/finalize-v06.py') }
    Smoke {
        if (-not $Output) { $Output='reports/synthetic-smoke-local' }
        & $taskPython -m dermascan.cli smoke-train $Output --tracking mlruns
    }
    Evaluate {
        if (-not $CalibrationPredictions -or -not $TestPredictions -or -not $Config -or -not $Output) {
            throw 'Fournir CalibrationPredictions, TestPredictions, Config et Output. Le Split et le Package doivent être approuvés.'
        }
        & $taskPython -m dermascan.cli evaluate-model $Split $Package $CalibrationPredictions $TestPredictions $Config $Output --mlflow-directory mlruns
    }
}
if ($LASTEXITCODE) { exit $LASTEXITCODE }
