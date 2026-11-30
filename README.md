# DayZ Flux

**An engineering platform for measuring and optimizing the DayZ client — not a
"magic FPS" mod.**

DayZ Flux is an open-source research and tooling project for DayZ 1.30 (Enforce
Script). It is conceptually inspired by Sodium, Lithium, FerriteCore,
ImmediatelyFast, Voxy and ModernFix, but every technique here is re-derived from
what the DayZ engine and its public scripting API actually expose. Nothing is
ported blindly, and no optimization is called successful without measurement.

> Design rule: **the game must do less unnecessary work, not look worse.**
> Visual quality, gameplay behavior, network sync and tactical visibility are
> invariants.

---

## What is verified today

| Capability | Status |
|---|---|
| Vanilla script tree indexed | ✅ 3,057 files / 443,318 lines (1.30.164.423) |
| Static analyzer (classes, methods, loops, hot paths) | ✅ working |
| Candidate registry with priority scoring | ✅ generated from real findings |
| Enforce Script compile gate (`dayz-script-validator`) | ✅ PASS/FAIL |
| External frame-time profiler (PresentMon/ETW-free) | ✅ implemented |
| A/B benchmark statistics (ABBA, percentiles, bootstrap CI) | ✅ implemented |
| Flux Core/Runtime/Inventory/UI script modules | ✅ compile-clean |
| In-game FPS delta of any module | ❌ **NOT_RUN** — no benchmark session executed yet |

The honest state of every experiment lives in
[`docs/PROJECT_STATE.md`](docs/PROJECT_STATE.md) and
[`docs/OPTIMIZATION_CANDIDATES.md`](docs/OPTIMIZATION_CANDIDATES.md).

---

## Quick start

```powershell
# 1. Environment check
.\flux.cmd doctor

# 2. Analyze the whole vanilla tree and rank candidates
.\flux.cmd analyze --root P:\scripts --out reports/analysis
.\flux.cmd candidates rank --top 25

# 3. Validate the experimental modules compile
.\flux.cmd validate

# 4. Show project status
.\flux.cmd status
```

Python 3.10+ is the only hard dependency for the analyzer. The profiler uses
built-in Windows performance counters; the benchmark harness consumes frame-time
CSV from any source (PresentMon, CapFrameX, or the bundled ETW-free sampler).

---

## Repository map

```
src/                 Enforce Script modules (Flux_*, each a DayZ addon)
tools/analyzer/      Flux Analyzer — static Enforce Script analysis
tools/profiler/      Frame-time + CPU/GPU/RAM sampler
tools/benchmark/     A/B scenario runner and statistics
tools/cli/           `flux` command dispatcher
research/            Engine map, external projects, measured notes
docs/                Durable project memory for human and AI contributors
benchmarks/          Scenario definitions, baselines, results
experiments/         Per-candidate experiment logs (one JSON per ID)
```

## Modules

- **Flux Core** — module registry, feature flags, config, counters, safe mode.
- **Flux Analyzer** — static analysis + candidate prioritization.
- **Flux Runtime** — config cache, dirty-state, frame-budget scheduler.
- **Flux Inventory** — dirty item updates, widget cache, preview lifecycle.
- **Flux UI** — idempotent widget state application.
- **Flux Effects / Audio** — lifecycle and duplicate-effect analysis.
- **Flux Assets** — P3D/LOD/material tooling (roadmap).
- **Flux Horizon** — HLOD / distant-world research (research-only; no invented
  GPU APIs).

## Non-goals / hard limits

DayZ Flux will **not** use DLL injection, process memory patching, engine hooks,
BattlEye bypasses, or anything that grants an unfair gameplay advantage. Where
the public API cannot reach a subsystem (GPU-driven rendering, true occlusion
culling, material batching), that limit is documented rather than faked.

## License

MIT for Flux code. Vanilla DayZ assets and scripts remain © Bohemia Interactive
a.s. and are only quoted for citation. See [`LICENSE`](LICENSE).
