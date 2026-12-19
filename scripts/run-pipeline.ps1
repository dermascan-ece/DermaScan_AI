param([switch]$Acquire, [string]$Archive, [string]$PadMetadata)
$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $taskRoot
if ($Archive) {
    $taskArguments = @('--frozen', 'dermascan', 'data', 'local-phase', '--archive', $Archive)
    if ($PadMetadata) { $taskArguments += @('--pad-metadata', $PadMetadata) }
    uv run @taskArguments
} else {
    if ($Acquire) {
        uv run --frozen dermascan data acquire ham10000 data/acquired/ham10000
        if ($LASTEXITCODE) { exit $LASTEXITCODE }
        uv run --frozen dermascan data extract data/acquired/ham10000/HAM10000_images_part_1.zip data/raw/ham10000/part1
        if ($LASTEXITCODE) { exit $LASTEXITCODE }
        uv run --frozen dermascan data extract data/acquired/ham10000/HAM10000_images_part_2.zip data/raw/ham10000/part2
        if ($LASTEXITCODE) { exit $LASTEXITCODE }
    }
    uv run --frozen dermascan pipeline data/metadata/ham10000-v4.parquet data/raw/ham10000 reports/local-ham-candidate
}
if ($LASTEXITCODE) { exit $LASTEXITCODE }
Write-Output 'Candidat non approuve. Aucun modele officiel entraine. Voir PROGRESS.md.'
