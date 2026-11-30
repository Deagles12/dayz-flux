# DayZ Flux project state

Updated: 2026-11-30

## Environment

- WorkDrive is mounted as `P:` and `P:\scripts` is readable (3,056 `.c` files).
- `E:\codex\dayz-development\.venv` has Python 3.11.9, pytest 9.2.0, and
  `dayz-script-validator`.
- Python unit suite: **40 passed**.
- Current worktree builds two PBOs (`Flux_Core.pbo`, `Flux_UI.pbo`) with
  AddonBuilder. Both current addons pass the validator against `P:\scripts`
  (checked individually; UI passes with `Flux_Core` supplied as external scripts).
- Validation with `--game-root F:\Steam\steamapps\common\DayZ` fails the
  vanilla-tree/build identity check: the WorkDrive tree differs from the
  installed `scripts.pbo` in 96 files and omits 3. This is an environment
  mismatch, not evidence that the addon itself fails compilation.
- PresentMon is not installed/discoverable. No captured frame data or
  A/B runs are present. Runtime performance state is **NOT_RUN**.
- DayZDiag and retail launch were not attempted. The available DayZ test
  workflow requires the managed dayz-mcp lifecycle, whose tools are unavailable
  in this session. Retail launch is user-managed only per the installed test
  workflow. Runtime/load state is **BLOCKED**.

## Analyzer

Regenerated 2026-11-30 from `P:\scripts`: 3,057 source files, 1,589 findings,
18 P0, 54 P1, 191 P2, 1,326 P3. These are static heuristic findings. No finding
is a measured bottleneck until its exact call path and runtime frequency are
established with profiling.

The requested line-by-line P0/P1 and six-module audits are **INCOMPLETE**. The
current working tree contains only `Flux_Core` and `Flux_UI`; Git HEAD contains
four additional addon trees that have uncommitted deletions in this checkout.
Those deletions were preserved. Do not describe the missing addons as audited,
compiled, or included in the current PBO build.

The row-by-row traceable inventory is `reports/audit/p0-p1-worklist.json`;
each entry explicitly remains `NOT_AUDITED` / `NOT_RUN` until its source and
runtime questions are answered. Environment/build evidence is in
`reports/environment-2026-11-30.json`.

## Experiments and acceptance

- No optimization is VERIFIED.
- `ui.notification_cache` remains experimental and runtime-unverified.
- No A/B benchmark, method timing, invocation count, memory capture, or five-run
  comparison has been recorded.
- Do not accept optimizations until vanilla / Flux-disabled / Flux-enabled
  captures exist under identical conditions and regression/runtime checks pass.

## Current worktree caution

The worktree was already dirty at session start: removals across the four addon
trees, edits to core/UI/CLI, and two untracked UI cache scripts. These were
preserved. Do not stage or commit these pre-existing changes without reviewing
their authorship and intent with the user.
