param(
    [Parameter(Mandatory)][ValidateSet('Install','Launch','Classic','Tests','Verify','Benchmark','Security')][string]$Action,
    [int]$Port=8530,
    [int]$ClassicPort=8532,
    [switch]$NoBrowser
)
$ErrorActionPreference='Stop'
if ($Port -lt 1024 -or $Port -gt 65535 -or $ClassicPort -lt 1024 -or $ClassicPort -gt 65535) { throw 'Port local invalide.' }
$taskCode=Split-Path -Parent $PSScriptRoot
$taskData=$taskCode
$taskConfig=Join-Path $taskCode 'local_paths.json'
if (Test-Path -LiteralPath $taskConfig) { $taskData=[IO.Path]::GetFullPath((Get-Content -LiteralPath $taskConfig -Raw | ConvertFrom-Json).data_home) }
if ($env:DERMASCAN_DATA_HOME) { $taskData=[IO.Path]::GetFullPath($env:DERMASCAN_DATA_HOME) }
$taskPython=Join-Path $taskCode '.venv/Scripts/python.exe'
$taskWeb=Join-Path $taskCode 'apps/research-dashboard'
$taskProof=Join-Path $taskCode 'reports/verification'
New-Item -ItemType Directory -Force -Path $taskProof | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $taskCode '.runtime') | Out-Null
$env:COVERAGE_FILE=Join-Path $taskCode '.runtime/.coverage'
$env:PYTHONUTF8='1'
$env:NEXT_TELEMETRY_DISABLED='1'
$env:OTEL_SDK_DISABLED='true'
$env:DERMASCAN_DATA_HOME=$taskData
$env:DERMASCAN_RESEARCH_STATE=Join-Path $taskCode '.runtime/research'
$env:PLAYWRIGHT_BASE_URL="http://127.0.0.1:$Port"
$env:MLFLOW_ENABLE_SYSTEM_METRICS_LOGGING='false'
$env:DVC_NO_ANALYTICS='1'
$env:UV_LINK_MODE='copy'
function Invoke-Checked([string]$Executable, [string[]]$Arguments) {
    & $Executable @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Echec de $Executable (code $LASTEXITCODE)." }
}
function Require-Python {
    if (-not (Test-Path -LiteralPath $taskPython)) { throw 'Executer INSTALLER.cmd avant cette action.' }
}
function Start-Research {
    Require-Python
    if (-not (Test-Path -LiteralPath (Join-Path $taskWeb 'out/index.html'))) { throw 'Build frontend absent : executer INSTALLER.cmd.' }
    $taskUrl="http://127.0.0.1:$Port"
    Invoke-Checked $taskPython @((Join-Path $taskCode 'scripts/start-research-service.py'),'api','--code',$taskCode,'--data',$taskData,'--port',"$Port")
    Write-Output "Application locale : $taskUrl"
    if (-not $NoBrowser -and $env:DERMASCAN_NO_BROWSER -ne '1') { Start-Process $taskUrl }
}
try {
    Set-Location -LiteralPath $taskCode
    switch ($Action) {
        Install {
            if (-not (Get-Command uv -ErrorAction SilentlyContinue) -or -not (Get-Command npm.cmd -ErrorAction SilentlyContinue)) { throw 'Installer uv et Node.js >=20.9 (LTS conseillee), puis relancer.' }
            Invoke-Checked uv @('sync','--frozen','--group','dev','--extra','acquisition','--extra','analytics','--extra','dashboard','--extra','tracking','--extra','reports','--extra','research')
            Set-Location -LiteralPath $taskWeb
            Invoke-Checked npm.cmd @('ci','--no-audit','--no-fund')
            Invoke-Checked npm.cmd @('run','build')
            Write-Output 'Installation terminee. Donnees reutilisees par local_paths.json ; aucun telechargement medical.'
        }
        Launch { Start-Research }
        Classic {
            Require-Python
            Invoke-Checked $taskPython @((Join-Path $taskCode 'scripts/start-research-service.py'),'classic','--code',$taskCode,'--data',$taskData,'--port',"$ClassicPort")
            if (-not $NoBrowser -and $env:DERMASCAN_NO_BROWSER -ne '1') { Start-Process "http://127.0.0.1:$ClassicPort" }
            Write-Output "Dashboard classique : http://127.0.0.1:$ClassicPort"
        }
        Tests {
            Require-Python
            $taskTestTemporary=Join-Path ([IO.Path]::GetTempPath()) ('dermascan-nextgen-'+[Guid]::NewGuid().ToString('N'))
            Set-Location -LiteralPath $taskData
            Invoke-Checked $taskPython @('-m','pytest',(Join-Path $taskCode 'tests/p2'),(Join-Path $taskCode 'tests/real'),"--basetemp=$taskTestTemporary",'--cov=dermascan',"--cov-report=json:$taskProof/nextgen-coverage.json","--junitxml=$taskProof/nextgen-final.xml")
            Set-Location -LiteralPath $taskCode
            Invoke-Checked $taskPython @('-m','ruff','check','src','tests','scripts')
            Invoke-Checked $taskPython @('-m','mypy')
            Set-Location -LiteralPath $taskData
            Invoke-Checked $taskPython @((Join-Path $taskCode 'scripts/acceptance-dashboard.py'))
            Set-Location -LiteralPath $taskCode
            Start-Research
            Set-Location -LiteralPath $taskWeb
            Invoke-Checked npm.cmd @('run','typecheck')
            Invoke-Checked npm.cmd @('test')
            Invoke-Checked npm.cmd @('exec','--','playwright','install','chromium','firefox','webkit')
            Invoke-Checked npm.cmd @('run','e2e')
            Write-Output 'Tests Python, Streamlit, types, composants et navigateurs termines.'
        }
        Verify {
            Require-Python
            Set-Location -LiteralPath $taskData
            Invoke-Checked $taskPython @('-m','dermascan.cli','data','verify-local','data/unified/v0.5.0/unified_catalogue.parquet','.', 'data/splits/v0.4.0/allhash_guard_unique','data/packages/P3-v0.6.0-candidate',(Join-Path $taskProof 'nextgen-data-fast.json'))
        }
        Benchmark {
            Start-Research
            Invoke-Checked $taskPython @((Join-Path $taskCode 'scripts/benchmark-research.py'),'--url',"http://127.0.0.1:$Port",'--output',(Join-Path $taskProof 'nextgen-load-after.json'))
        }
        Security {
            Require-Python
            Invoke-Checked uvx @('--from','pip-audit','pip-audit','--path',(Join-Path $taskCode '.venv/Lib/site-packages'),'-f','json','-o',(Join-Path $taskProof 'nextgen-pip-audit.json'))
            & uvx --from bandit bandit -r src/dermascan -f json -o (Join-Path $taskProof 'nextgen-bandit.json')
            if ($LASTEXITCODE -gt 1) { throw 'Bandit non execute correctement.' }
            $taskBandit=Get-Content -LiteralPath (Join-Path $taskProof 'nextgen-bandit.json') -Raw | ConvertFrom-Json
            if (@($taskBandit.results | Where-Object { $_.issue_severity -in @('HIGH','MEDIUM') }).Count) { throw 'Alertes Bandit significatives a examiner.' }
            Set-Location -LiteralPath $taskWeb
            & npm.cmd audit --json | Set-Content -LiteralPath (Join-Path $taskProof 'nextgen-npm-audit.json') -Encoding UTF8
            $taskNpm=Get-Content -LiteralPath (Join-Path $taskProof 'nextgen-npm-audit.json') -Raw | ConvertFrom-Json
            if (-not $taskNpm.metadata -or $taskNpm.metadata.vulnerabilities.total -ne 0) { throw 'Audit npm incomplet ou alertes a examiner.' }
            Write-Output 'Audits Python/JavaScript executes ; DVC reste suspendu. Rust experimental sans dependances tierces, non actif.'
        }
    }
    exit 0
} catch { Write-Error $_; exit 1 }
