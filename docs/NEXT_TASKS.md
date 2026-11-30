# Next tasks

1. Expose/restore the supported managed DayZDiag launch lifecycle in this
   development session; do not bypass it with a direct executable launch.
2. Protect the Mod Studio personal test world and its existing mod set. Prepare
   an isolated disposable test profile/server before runtime installation.
3. Run A (vanilla), B (Flux loaded with all features off), C (one UI feature on)
   in identical scenarios, at least five captures per arm, with PresentMon and
   system sampling. Save raw CSVs, logs, EnProfiler reports, settings, and run
   metadata under `benchmarks/results`.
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
