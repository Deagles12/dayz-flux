# Phase 3 — Runtime research and verified optimization

Date: 2026-11-30. Target: Steam build 27029119, DayZ 1.30.164.423.

## Environment and source identity

- WorkDrive is mounted at `P:` and `P:\scripts` is readable (3,056 `.c` files).
- The installed client's `dta\scripts.pbo` was hashed and extracted to the ignored `build/vanilla-1.30.164423/scripts` tree (3,059 `.c` files). PBO SHA-256: `EA75A8FFB69304F2EE15C0DD60094A93E033A516A08A26D1EAF4C7EA25D91C60`.
- WorkDrive is not the installed source: 94 code-token differences, 2 comment/whitespace-only differences, and 3 files only in the installed PBO. No vanilla files were changed.
- Validator passed Flux_Core and Flux_UI against the exact extracted tree and installed game root. `flux validate --game-root` now prefers that exact extraction when present. `flux doctor --json` passed after restoring `P:` and setting `PRESENTMON_PATH` for this process.
- Python suite: 44 passed. AddonBuilder packed `Flux_Core.pbo` (4,987 bytes) and `Flux_UI.pbo` (10,848 bytes) into ignored `build/@Flux-Experimental/addons`.
- Four addon trees are pre-existing uncommitted deletions. Their last committed source was reviewed and compile-validated in isolation, but the experimental build contains only the two add-ons present in the active tree. No deleted files were restored.

## Analyzer audit status

The exact-source analyzer currently reports 1,562 findings: 14 P0, 43 P1, 169 P2, 1,336 P3. The historical 18 P0 / 54 P1 report is stale: its input was the older WorkDrive tree and its scoring/rule semantics predate the corrections noted below. The complete exact-source P0/P1 set is 57, not 72.

Two systematic analyzer errors were demonstrated with focused tests and corrected:

1. `ConfigGetChildName(path, index, outName)` is indexed enumeration; moving it outside its loop changes which child name is returned. It is now informational rule `FLX-R033`, not the critical general config getter rule.
2. `OnRPC` and `OnEvent` are event callbacks, not frame callbacks. They are no longer treated as per-frame methods by the analyzer.

These are false-positive rule classifications, not evidence that the individual functions are harmless. Current exact-source P0/P1 entries remain heuristic. All 57 target method bodies were located and hashed; static textual reference samples are recorded in `reports/audit/p0-p1-audit.json`. UI methods identified as frame callbacks are candidates only while their UI is active; config viewer, scene editor, and script-console rows are debug/tool interactions; action/crafting/config setup rows are event or lifecycle paths. Text search is not a resolved virtual/event call graph. A source-level scan cannot establish actual runtime call rate or duration. There is no observed method timing or runtime invocation count. Manual class/caller semantics and runtime portions of the requested audit remain incomplete.

## Flux modules reviewed and experimental build

The current checkout contains Flux_Core and Flux_UI; four other addon trees are pre-existing deletions. I reviewed their last committed implementations read-only from Git and validated isolated copies of all six add-ons against the exact script source (all six PASS). The deleted modules are not silently restored or packaged:

| Module | Code/API/compatibility review | Runtime/value verdict |
|---|---|---|
| Flux_Core | Current tree passes exact validator; config/feature flags use script APIs and load at mission init | Current tree has no module registry/frame dispatcher. COMPILED, runtime NOT_RUN. |
| Flux_UI | Current tree passes exact validator with Flux_Core external scripts | Three cache overrides execute only when opted in; each has vanilla fallback. No measured benefit/runtime compatibility result. |
| Flux_Compatibility (last committed) | Isolated exact-source validator PASS; uses `GetGame().GetVersion` and Flux registry helpers | Reports/logs compatibility but does not optimize gameplay. No benefit demonstrated. |
| Flux_Effects (last committed) | Isolated exact-source validator PASS; uses `GetGame().GetTime` and map helpers | No vanilla call sites; cooldown can suppress visible effects. Module OnFrame adds counter work if enabled. Rejected as generic optimization. |
| Flux_Inventory (last committed) | Isolated exact-source validator PASS; `EnumerateInventory` is valid | Snapshot allocates/traverses each capture, compares only classname counts, and can miss same-class swaps/location changes. No vanilla UI integration; rejected as a performance implementation. |
| Flux_Runtime (last committed) | Isolated exact-source validator PASS; diagnostics call previously committed helpers | Diagnostic wrapper only; module adds per-frame counter work if enabled. No workload optimization. |

The last committed registry required a module feature flag before `OnInit`/`OnFrame`; these modules contain no vanilla integration that enables those flags. Their helpers had no demonstrated consumers. Exact validation proves syntax and symbol resolution only.

Three current UI cache overrides are feature-flagged and have vanilla `super` fallback:

| Feature | Static opportunity | State |
|---|---|---|
| `ui.notification_cache` | Five widget-tree searches per fading timer widget in `NotificationUI.Update`; not five per every active notification | COMPILED, runtime NOT_RUN |
| `ui.handspreview_cache` | Two widget-tree searches per inventory UI update while hands icon is visible | COMPILED, runtime NOT_RUN; console mouse/keyboard gate preserved |
| `hud.heatbuffer_cache` | Reuses stage widget references in the client heat HUD | COMPILED, runtime NOT_RUN |

Unknown features now default off; add a feature name to `EnabledFeatures` in `$profile:Flux/flux.json` to opt in. `DisabledModules` remains a deny list applied after opt-ins. None of these patches is accepted or `VERIFIED`: no runtime test, baseline, A/B capture, repeat, EnProfiler measurement, or regression gameplay result exists. The packed directory is therefore an **experimental, opt-in, unverified build**, not a performance release. Exact PBOs were built after validation.

## Benchmark results

No game was launched and no benchmark was run. PresentMon 2.6.0 is now available locally, verified as Intel-signed (SHA-256 `B2A706BC6AD475749E3B7E3409263AA1E6906D45BDCF993F6DBC0F660188F1AF`), and its CLI help was checked. DayZDiag managed-launch tools are not exposed in this session. The DayZ Mod Studio project already contains a real user's large dependency list and persistence configuration; its documented test loop can rotate/replace test storage when the effective mod set changes. It was not run against that personal test server or world. Experimental PBOs are unsigned because no private/public key pair is configured.

All measurements requested (average FPS, 1%/0.1% lows, P95/P99 frametime, CPU, RAM, VRAM, per-method time/count, stutter rate) are **NOT_RUN**. Repeats per arm: 0. No raw benchmark files are claimed.

## Renderer boundary

See `docs/RENDERER_RESEARCH.md` for the source-based project-by-project assessment. No Enforce API was confirmed for runtime visibility control, resolution LOD selection, static geometry batching, HLOD/impostors, render-thread resource streaming, or engine frustum/occlusion culling. No renderer patch or asset was implemented.

## Outcomes

- Confirmed: exact installed script source recovered; P: available; exact-source validation passes for the two present addons; 43 Python tests pass; experimental PBOs pack.
- Corrected: analyzer severity/path classification for indexed config enumeration and event callbacks; HandsPreview cache now preserves the vanilla console input condition.
- Rejected: no optimization can be accepted on static counts alone. No fabricated gain is reported.
- BLOCKED: managed DayZDiag launch, runtime smoke test, EnProfiler capture, A/B benchmark, five-repeat comparisons, memory/GPU captures, and complete per-finding runtime audit.
- Next: expose the supported managed diag lifecycle; protect a disposable test profile; run one controlled vanilla/Flux-disabled/feature-enabled UI scenario before considering any acceptance.
