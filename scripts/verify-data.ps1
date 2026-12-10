param([switch]$Full)
& (Join-Path $PSScriptRoot 'p2.ps1') -Action Verify -Full:$Full
exit $LASTEXITCODE
