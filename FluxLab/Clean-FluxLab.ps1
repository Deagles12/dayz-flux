$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$expected = Join-Path $repo 'FluxLab'
$lab = (Resolve-Path $PSScriptRoot).Path
if ($lab -ne $expected) { throw "Refusing unexpected target: $lab" }
$protected = @('F:\Steam\steamapps\common\DayZ', 'F:\Steam\steamapps\common\DayZServer', 'P:\scripts')
foreach ($target in @((Join-Path $lab 'profiles'), (Join-Path $lab 'mission\dayzOffline.chernarusplus\storage_1'), (Join-Path $lab 'results\raw'))) {
    $absolute = [IO.Path]::GetFullPath($target)
    if ($protected | Where-Object { $absolute.StartsWith($_, [StringComparison]::OrdinalIgnoreCase) }) { throw "Refusing protected path: $absolute" }
}
$activeLabRuns = @(Get-CimInstance Win32_Process -Filter "Name='DayZDiag_x64.exe' OR Name='DayZServer_x64.exe'" -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -like '*FluxLab*' })
if ($activeLabRuns.Count -gt 0) { throw 'FluxLab processes are present. Close them in their game windows, then retry.' }
foreach ($target in @((Join-Path $lab 'profiles'), (Join-Path $lab 'mission\dayzOffline.chernarusplus\storage_1'), (Join-Path $lab 'results\raw'))) {
    if (Test-Path -LiteralPath $target) { Remove-Item -LiteralPath $target -Recurse -Force }
}
Write-Host 'Removed only FluxLab profiles, copied mission persistence, and raw results.'
