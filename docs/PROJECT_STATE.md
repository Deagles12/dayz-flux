# DayZ Flux project state

Updated: 2026-11-30

## Environment

- WorkDrive is mounted as `P:` and `P:\scripts` is readable (3,056 `.c` files).
- Installed target is DayZ 1.30.164.423, Steam buildid 27029119. Its `scripts.pbo` was extracted to ignored `build/vanilla-1.30.164423/scripts` (3,059 `.c` files; SHA-256 in `reports/analysis/source-sync-27029119.json`). WorkDrive differs by 94 code-token files, 2 comment/whitespace-only files, and 3 files only in the installed PBO.
- Current Flux_Core and Flux_UI pass the script validator against that exact extracted source and the installed game root. Successful exact build validation returned exit 0 / PASS.
- `flux validate --game-root` now prefers the exact extracted source tree when present; `flux doctor --json` passes after restoring `P:` and setting `PRESENTMON_PATH` for this process.
- Python unit suite: **43 passed**.
- AddonBuilder produced `build/@Flux-Experimental/addons/Flux_Core.pbo` (4,956 bytes) and `Flux_UI.pbo` (10,848 bytes). Build artifacts and exact script extraction are ignored.
- PresentMon 2.6.0 is available at `build/tools/PresentMon-2.6.0-x64.exe`; Intel Authenticode signature verified. WPR is present but idle. DayZDiag managed launch integration is not exposed in this session.

## Analyzer and audit

- Exact-source analyzer: 3,059 `.c` files, 1,562 findings, 14 P0, 43 P1, 169 P2, 1,336 P3, zero parser warnings.
- The earlier 18 P0 / 54 P1 count came from a stale WorkDrive source and earlier rule/parser behavior. Exact-source/current-rule inventory is 14 P0 / 43 P1.
- Demonstrated analyzer false positives: `ConfigGetChildName` indexed enumeration was misclassified as a hoistable config read; `OnRPC` and `OnEvent` were incorrectly treated as frame methods. Rules were corrected with regression tests.
- All 57 current P0/P1 target method bodies were located and hashed; static textual references are in `reports/audit/p0-p1-audit.json`. The dynamic caller graph, actual rates, manual semantics for every class/caller, per-method false-positive verdicts, and impact remain incomplete/NOT_RUN.
- Four addon trees (Compatibility, Effects, Inventory, Runtime) are pre-existing uncommitted deletions in this worktree. Their last committed source was reviewed and each addon passed the exact-source script validator in an isolated extracted copy. They are small helpers rather than integrated client optimizations; inventory snapshot performs full enumeration plus allocations and can miss entity swaps with same-class counts, and effect dedupe can suppress visual events without a proven call-site policy. They remain removed from the build. See `docs/PHASE3_REPORT.md`.

## Experimental optimizations and runtime state

- `ui.notification_cache`, `ui.handspreview_cache`, and `hud.heatbuffer_cache` use opt-in feature flags and vanilla `super` fallback. Unknown features default off; `EnabledFeatures` opts in. HandsPreview preserves the vanilla console mouse/keyboard condition.
- The three patches compile and pack. They are **COMPILED, runtime NOT_RUN**, not accepted and not VERIFIED.
- No DayZ/DayZDiag client or server was launched. No A/B run, EnProfiler capture, PresentMon CSV, FPS/frametime/memory/VRAM capture, method timing/call count, or stutter statistic exists. Repeats per arm: 0. Do not infer a gain.
- Experimental PBO directory: `build/@Flux-Experimental`. Its sample profile has every feature disabled. Runtime installation and loading remain untested.

## Worktree ownership

The checkout began dirty: pre-existing edits/deletions across core/UI/CLI/analyzer, the removal of four add-ons, and two untracked cache scripts. Those changes have been preserved. Current task-specific edits are being staged separately; never use `git add -A` here.
