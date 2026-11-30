# Next tasks

1. Install/restore a matching DayZ 1.30.164.423 Diag server binary or expose
   the approved managed Diag lifecycle. Keep the current retail server's
   `verifySignatures=0` / `BattlEye=0` config out of the test path.
2. Run `FluxLab/Prepare-FluxLab.ps1`, verify its isolated mission/profile/key
   setup, and start the compatible client/server only through the authorized
   managed launcher or a user-driven manual run.
3. Run A (vanilla), B (Flux loaded with all features off), C (one UI feature on)
   in identical scenarios, at least five captures per arm, with PresentMon and
   system sampling. Save raw CSVs, logs, EnProfiler reports, settings, and run
   metadata under `FluxLab/results/raw`.
4. Manually inspect every class and dynamic caller represented by the 57
   exact-build P0/P1 rows in `reports/audit/p0-p1-audit.json`; add server/client
   and event-registration evidence, and resolve each heuristic false-positive
   verdict. Do not use textual reference counts as runtime counts.
5. Reassess the three UI caches independently after runtime results. Keep only
   candidates with repeatable, user-visible performance gain and no functional
   regressions; otherwise remove their overrides.
6. Continue renderer API research only when a 1.30 Enforce declaration exposes
   the required data/control path; do not pursue engine injection or asset
   visibility reductions.
