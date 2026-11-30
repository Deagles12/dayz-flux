$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$lab = (Resolve-Path $PSScriptRoot).Path
if ($lab -ne (Join-Path $repo 'FluxLab')) { throw "Unexpected lab path: $lab" }

$dayz = 'F:\Steam\steamapps\common\DayZ'
$server = 'F:\Steam\steamapps\common\DayZServer'
$mission = Join-Path $lab 'mission\dayzOffline.chernarusplus'
$out = Join-Path $lab 'package\@Flux-Experimental'

foreach ($path in @($dayz, $server)) {
    if (-not (Test-Path -LiteralPath $path)) { throw "Required installed resource not found: $path" }
}
$runningFluxLab = @(Get-CimInstance Win32_Process -Filter "Name='DayZDiag_x64.exe' OR Name='DayZServer_x64.exe'" -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -like '*FluxLab*' })
if ($runningFluxLab.Count -gt 0) { throw 'A FluxLab game process is running; close it before preparing/re-signing files.' }
if (-not (Test-Path -LiteralPath (Join-Path $dayz 'DayZDiag_x64.exe'))) { throw 'DayZDiag_x64.exe is missing.' }
$diagServer = Join-Path $server 'DayZDiag_x64.exe'
if (-not (Test-Path -LiteralPath $diagServer)) { throw 'No DayZDiag_x64.exe exists beside the installed server. Runtime preparation is blocked; do not substitute DayZServer_x64.exe.' }

New-Item -ItemType Directory -Force -Path `
    (Join-Path $lab 'profiles\client'), (Join-Path $lab 'profiles\server'), `
    (Join-Path $lab 'results\raw'), (Split-Path $mission -Parent) | Out-Null
if (-not (Test-Path -LiteralPath (Join-Path $mission 'init.c'))) {
    throw 'A clean, independently verified vanilla mission is required at FluxLab\mission\dayzOffline.chernarusplus. The installed server mission contains custom mod code and is deliberately not copied.'
}
if (Test-Path -LiteralPath (Join-Path $mission 'storage_1')) { throw 'FluxLab mission contains persistence data; inspect/remove only the FluxLab copy before continuing.' }
$serverCfg = @'
hostName = "FluxLab Local";
password = "";
passwordAdmin = "";
maxPlayers = 2;
verifySignatures = 2;
forceSameBuild = 1;
disableVoN = 1;
disable3rdPerson = 0;
disableCrosshair = 0;
instanceId = 17130;
steamQueryPort = 2325;
BattlEye = 1;
class Missions { class DayZ { template = "dayzOffline.chernarusplus"; }; };
'@
Set-Content -LiteralPath (Join-Path $lab 'serverDZ.cfg') -Value $serverCfg -Encoding ASCII
$fluxConfig = '{"Enabled":true,"Diagnostics":false,"VerboseLog":false,"EnabledFeatures":[],"DisabledModules":[]}'
New-Item -ItemType Directory -Force -Path (Join-Path $lab 'profiles\client\Flux'), (Join-Path $lab 'profiles\server\Flux') | Out-Null
Set-Content -LiteralPath (Join-Path $lab 'profiles\client\Flux\flux.json') -Value $fluxConfig -Encoding ASCII
Set-Content -LiteralPath (Join-Path $lab 'profiles\server\Flux\flux.json') -Value $fluxConfig -Encoding ASCII

@{
    clientExe = Join-Path $dayz 'DayZDiag_x64.exe'
    serverExe = $diagServer
    mission = Join-Path $lab 'mission\dayzOffline.chernarusplus'
    mod = $out
    clientProfiles = Join-Path $lab 'profiles\client'
    serverProfiles = Join-Path $lab 'profiles\server'
    serverConfig = Join-Path $lab 'serverDZ.cfg'
    port = 2322
    runtimeStatus = 'Prepared only when a matching Diag server exists; retail server is not supported.'
} | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $lab 'lab-config.json') -Encoding UTF8

Write-Host 'FluxLab prepared without launching a process.'
Write-Host "Mission copy: $(Join-Path $lab 'mission\dayzOffline.chernarusplus')"
Write-Host "Flux config: $(Join-Path $lab 'profiles\client\Flux\flux.json') (all features off)"
Write-Host 'Package/key preparation is deferred until fresh Flux PBOs are built and validated.'
