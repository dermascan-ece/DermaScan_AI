param([switch]$Versioning)
$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $taskRoot
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    throw 'Installer uv depuis https://docs.astral.sh/uv/getting-started/installation/ puis relancer.'
}
$env:UV_CACHE_DIR = Join-Path $taskRoot '.runtime/uv-cache'
$env:UV_PYTHON_INSTALL_DIR = Join-Path $taskRoot '.runtime/python'
$env:DVC_SITE_CACHE_DIR = Join-Path $taskRoot '.runtime/dvc-site-cache'
$env:DVC_GLOBAL_CONFIG_DIR = Join-Path $taskRoot '.runtime/dvc-global'
$env:DVC_SYSTEM_CONFIG_DIR = Join-Path $taskRoot '.runtime/dvc-system'
$env:DVC_NO_ANALYTICS = '1'
$env:DVC_STUDIO_OFFLINE = 'true'
$taskExtras = @('--extra', 'acquisition', '--extra', 'analytics', '--extra', 'dashboard', '--extra', 'tracking', '--extra', 'reports')
if ($Versioning) { Write-Warning 'DVC est suspendu pour 0.6.0; aucun outil DVC ne sera installe ou execute. Voir docs/p2/SECURITY_REVIEW.md.' }
uv sync --frozen --group dev @taskExtras
if ($LASTEXITCODE) { exit $LASTEXITCODE }
& (Join-Path $taskRoot '.venv/Scripts/python.exe') -m dermascan.cli --help
if ($LASTEXITCODE) { exit $LASTEXITCODE }
Write-Output 'Installation locale terminée. Guide : docs/p2/README.md'
