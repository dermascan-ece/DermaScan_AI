param(
    [Parameter(Mandatory)][string]$Split,
    [Parameter(Mandatory)][string]$Package,
    [Parameter(Mandatory)][string]$CalibrationPredictions,
    [Parameter(Mandatory)][string]$TestPredictions,
    [Parameter(Mandatory)][string]$Config,
    [Parameter(Mandatory)][string]$Output
)
& (Join-Path $PSScriptRoot 'p2.ps1') -Action Evaluate @PSBoundParameters
exit $LASTEXITCODE
