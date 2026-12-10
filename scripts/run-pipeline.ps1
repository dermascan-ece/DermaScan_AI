param([switch]$Acquire)
$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $taskRoot
$env:DVC_SITE_CACHE_DIR = Join-Path $taskRoot '.runtime/dvc-site-cache'
$env:DVC_GLOBAL_CONFIG_DIR = Join-Path $taskRoot '.runtime/dvc-global'
$env:DVC_SYSTEM_CONFIG_DIR = Join-Path $taskRoot '.runtime/dvc-system'
$env:DVC_NO_ANALYTICS = '1'
$env:DVC_STUDIO_OFFLINE = 'true'
if ($Acquire) {
    uv run dermascan data acquire ham10000 data/acquired/ham10000
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
    uv run dermascan data extract data/acquired/ham10000/HAM10000_images_part_1.zip data/raw/ham10000/part1
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
    uv run dermascan data extract data/acquired/ham10000/HAM10000_images_part_2.zip data/raw/ham10000/part2
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
uv run dvc repro
if ($LASTEXITCODE) { exit $LASTEXITCODE }
Write-Output 'Découpage candidat produit. Revue de deux membres requise avant approbation.'
