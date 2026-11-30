# FluxLab (isolated DayZ 1.30 test harness)

This lab is deliberately outside the normal mod build. It expects a clean,
independently verified copy of the official Chernarus offline mission, fresh
profiles, and separate raw results. It never touches the DayZ Modding Studio
project/world or installed mission. Do not point it at the existing
`DayZServer\serverDZ.cfg` (its current settings disable signature verification
and BattlEye).

## State

- Client/server runtime: **BLOCKED** until a supported local Diag server binary
  and user-initiated launch are available. No game has been started here.
- The official Diag client exists at `F:\Steam\steamapps\common\DayZ\DayZDiag_x64.exe`.
- The official dedicated server install does not expose a Diag executable. A
  retail server cannot accept a Diag client. Do not substitute it or relax
  signature/BattlEye settings.
- A three-arm plan and capture recipe are in `plan.md`.

## Create a clean lab copy

Run `Prepare-FluxLab.ps1` from PowerShell after obtaining a clean, independently
verified vanilla mission at `FluxLab\mission\dayzOffline.chernarusplus`. It
creates fresh client/server profiles and writes isolated configs. It does not
start a game or copy the installed server's mission. Re-running it does not
delete anything; use the cleanup command below only after manually confirming
FluxLab processes are closed.

The current server install has no Diag executable, and its mission contains
custom mod code. Preparation fails closed until a matching Diag server and
clean mission are provided. Package signing is deferred until freshly validated
experimental PBOs are available.

```powershell
PowerShell -NoProfile -ExecutionPolicy Bypass -File .\FluxLab\Prepare-FluxLab.ps1
```

When runtime is unblocked, keep the generated private signing key under
`FluxLab\keys` (git-ignored). Do not publish it. Raw captures and logs are
machine-specific and ignored.

## Cleanup

After closing only the FluxLab game windows yourself:

```powershell
PowerShell -NoProfile -ExecutionPolicy Bypass -File .\FluxLab\Clean-FluxLab.ps1
```

The cleaner refuses to run if the canonical FluxLab directory is not the exact
repository child and removes only its `profiles`, copied mission storage, and
`results/raw` data. It does not remove keys or configs.
