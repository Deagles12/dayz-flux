#!/usr/bin/env pwsh
# DayZ Flux CLI wrapper. Usage: ./flux.ps1 status --json
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
& python (Join-Path $root "tools/cli/flux_cli/main.py") @args
exit $LASTEXITCODE
