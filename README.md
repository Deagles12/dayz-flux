# DayZ Flux

[Install the Python tools and run a controlled ABBA benchmark](INSTALL.md) | [Third-party notice](THIRD_PARTY.md)

**A measurement-first optimization platform for the DayZ client — not a
"magic FPS" mod.**

DayZ Flux instruments, analyzes and benchmarks the DayZ 1.30 Enforce Script
runtime, then proposes and verifies changes that make the game execute *less
unnecessary work*. It is inspired in spirit by Sodium, Lithium, FerriteCore and
ImmediatelyFast, but nothing is ported blindly: every rule is re-derived from
what the DayZ engine and its public scripting API actually expose, and no
optimization is called successful without an A/B measurement.

> **Design rule:** the game must do less unnecessary work, not look worse.
> Visible geometry, tactical effects (smoke, muzzle flash, night darkness, fog),
> audio cues, gameplay behavior and network sync are invariants.

DayZ Flux is not a cheat, a shader pack, or a client patch. It uses no DLL
injection, no process memory patching, no engine hooks and no BattlEye
interaction.

---

## Release status

Research preview. The analyzer and benchmark tooling are available for evaluation, but no in-game FPS improvement has been established. Do not deploy experimental modules on production servers or interpret static findings as measured bottlenecks. Reproduce results on your own licensed DayZ installation and review the third-party notice before redistributing any generated reports.

## Status at a glance

| Area | State |
|---|---|
| Target build | DayZ **1.30.164.423** |
| Vanilla corpus indexed | **3,057 files · 465,940 lines · 7,270 classes · 27,872 methods** |
| Static analyzer (lexer → block tree → 32 hot-path rules) | ✅ working |
| Candidate registry (priority-scored, deterministic IDs) | ✅ 1,589 findings (P0 18 · P1 54 · P2 191 · P3 1,326) |
| `flux` CLI (doctor / analyze / candidates / validate / benchmark / status) | ✅ working |
| Enforce Script compile gate (`dayz-script-validator`) | ✅ PASS/FAIL wired |
| Frame-time profiler + A/B statistics (ABBA, bootstrap CI) | ✅ implemented |
| Flux Core / Runtime / Inventory / UI / Effects / Compatibility modules | ✅ compile-clean |
| In-game FPS delta of any module | ❌ **NOT_RUN** — no benchmark session has been executed yet |

The registry is a triage list of *candidates*, not a list of confirmed
bottlenecks. Any row with `runtime_status: NOT_RUN` remains an unproven
hypothesis. The single source of truth is
[`docs/OPTIMIZATION_CANDIDATES.md`](docs/OPTIMIZATION_CANDIDATES.md) plus the
per-candidate records in [`experiments/`](experiments/).

---

## How it works

```
  P:\scripts (vanilla, read-only)
        │
        ▼
  ┌──────────────┐   lexer → block tree → class/method model
  │ Flux Analyzer│   → 32 detectors → scored findings
  └──────┬───────┘
         │  reports/analysis/{findings.json, findings.csv, summary.json, index}
         ▼
  ┌──────────────┐   deterministic candidate IDs + priority bands
  │  Registry    │   score = 100 × √(raw / max_raw), 0..100
  └──────┬───────┘
         │  experiments/<ID>.json  (one record per candidate)
         ▼
  ┌──────────────┐   Flux_* Enforce modules, one candidate per change
  │  Implement   │   → `flux validate` (compile gate)
  └──────┬───────┘
         │
         ▼
  ┌──────────────┐   profiler → frame-time CSV → bootstrap 95% CI
  │  Measure     │   → VERIFIED only if CI excludes zero
  └──────────────┘
```

### Lifecycle of a candidate

```
DISCOVERED → RESEARCHING → BASELINE_MEASURED → IMPLEMENTED → COMPILED
           → TESTED → VERIFIED

(or REJECTED / BLOCKED / INCONCLUSIVE)
```

One candidate per change. `COMPILED` only means the script parses and resolves
against vanilla; it is never called a speedup. A patch that merely compiles is
not `VERIFIED`.

---

## Requirements

- **Windows** (the CLI and profiler target the Windows DayZ client).
- **Python 3.10+**. Shipped tools are standard-library only.
- **Vanilla DayZ scripts** for analysis, mounted at `P:\scripts` (via `subst P:
  ...`). Not shipped in this repo — they are Bohemia Interactive's content.
- **`dayz-script-validator`** for the compile gate. Found via
  `DAYZ_SCRIPT_VALIDATOR`, the default tools path, or `PATH`.
- Optional, only for capture/build: PresentMon, `nvidia-smi`, DayZ Tools
  (`AddonBuilder`).

Use `flux doctor` to check all of the above.

---

## Quick start

```powershell
# 1. Environment check (mounts P: if --mount is given)
.\flux.cmd doctor

# 2. Analyze the vanilla tree and rank candidates
.\flux.cmd analyze --root P:\scripts --out reports/analysis
.\flux.cmd candidates rank --limit 25

# 3. Inspect one candidate and open an experiment record
.\flux.cmd candidates show FLX-R010-1bdc80
.\flux.cmd experiment create FLX-R010-1bdc80

# 4. Compile-gate every module under src/
.\flux.cmd validate

# 5. A/B benchmark from frame-time CSVs (PresentMon / CapFrameX / sampler)
.\flux.cmd benchmark list
.\flux.cmd benchmark compare --scenario 04-chernogorsk --a runA/*.csv --b runB/*.csv

# 6. Project status and a human-readable report
.\flux.cmd status
.\flux.cmd report
```

`flux.cmd` and `flux.ps1` are thin wrappers around
`tools/cli/flux_cli/main.py`; every read command supports `--json` and stable
exit codes (`0` ok, `1` gate failed, `2` usage/environment, `3` not found).

### CLI surface

| Command | Purpose | Needs the game? |
|---|---|---|
| `doctor` | Verify Python, git, `P:`, validator, AddonBuilder, PresentMon. | No |
| `analyze` | Run the static analyzer over a script tree. | Vanilla scripts only |
| `candidates` | List / rank / show scored candidates. | No |
| `experiment` | Create, inspect, compile-gate, compare candidate records. | Compile gate yes |
| `validate` | `dayz-script-validator` gate for all `src/*` addons. | Validator |
| `build` | Plan (`--pack` to execute) PBO packing with AddonBuilder. | DayZ Tools |
| `compatibility` | Static `modded class` conflict scan. | Optional vanilla index |
| `benchmark` | List scenarios, import baselines, compare runs, schedule ABBA. | Recorded CSVs |
| `status` / `report` | Machine-readable state / generated markdown report. | No |
| `test` | Run the Python test suite (`pytest`). | No |

---

## Repository map

```
src/                 Enforce Script addons (Flux_*, one folder = one PBO)
  Flux_Core/           config, feature flags, module registry, config cache,
                       counters, frame scheduler, safe mode
  Flux_Runtime/        dirty-state cache, runtime diagnostics
  Flux_Inventory/      inventory snapshot, dirty item/widget handling
  Flux_UI/             notification and widget caching, idempotent binders
  Flux_Effects/        effect de-duplication and lifecycle gating
  Flux_Compatibility/  static conflict surface and mission hook
tools/
  analyzer/            flux_analyzer — lexer, parser, 32 rules, CLI, reports
  profiler/            frame-time loader + PresentMon/system sampler
  benchmark/           CSV import, ABBA compare, bootstrap statistics
  cli/                 flux command dispatcher
benchmarks/            scenario definitions (17) and baseline/result layout
experiments/           one JSON record per candidate (hypothesis → evidence)
reports/analysis/      generated findings, summaries and class index
research/              generated vanilla engine map
docs/                  generated candidate registry + durable project memory
scripts/               scenario generation and experiment seeding helpers
tests/                 pytest suite for analyzer, stats, frames
```

---

## Modules

All modules are **compile-clean** and **runtime-unverified**. Each is gated by a
feature flag and falls back to vanilla behavior when disabled.

| Module | Responsibility | Runtime |
|---|---|---|
| **Flux Core** | Module registry, feature flags, config cache, counters, frame-budget scheduler, safe mode. | NOT_RUN |
| **Flux Runtime** | Dirty-state cache and runtime diagnostics for event-driven updates. | NOT_RUN |
| **Flux Inventory** | Dirty item updates, inventory snapshots, preview lifecycle. | NOT_RUN |
| **Flux UI** | Idempotent widget state application and notification widget caching. | NOT_RUN |
| **Flux Effects** | Duplicate-effect detection and lifecycle gating. | NOT_RUN |
| **Flux Compatibility** | Static `modded class` conflict surface and mission lifecycle hook. | NOT_RUN |

Disabled by default at the player's discretion; nothing here should be shipped
as "faster" until a benchmark says so.

---

## Analyzer rules

The analyzer strips comments/strings, builds a brace/block tree, models classes
and methods, and runs 32 detectors across seven categories: `runtime`, `memory`,
`inventory`, `ui`, `effects`, `audio`, `architecture`. Examples:

| Rule | Detects | Category |
|---|---|---|
| `FLX-R003` | `ConfigGet*` inside a loop | runtime |
| `FLX-R007` | Nested loops (O(n²) candidate) | runtime |
| `FLX-R008` | Spatial query inside a loop | runtime |
| `FLX-R010` | `FindAnyWidget` in a per-frame method | ui |
| `FLX-R016` | Repeated `GetPlayer()` in one method | runtime |
| `FLX-R020` | Inventory enumeration in a per-frame path | inventory |
| `FLX-R030` | Object allocation per loop iteration | memory |

Each finding records the exact `file:line`, enclosing `class::method`, whether
it sits in a loop or per-frame callback, and a priority score:

```
raw   = impact × frequency_weight × (1 + log2(1 + count)) / (effort × risk)
score = 100 × sqrt(raw / max_raw)      # 0..100 across the corpus
band  = P0 (≥80) | P1 (≥60) | P2 (≥40) | P3 (<40)
```

This is a triage heuristic. It never proves latency.

---

## Benchmark discipline

- 17 scenarios: empty field, dense forest, cities, large player base, many
  items/containers, full inventory, rain, night, driving, zone traversal, long
  session, many effects, modded server.
- **ABBA** ordering to cancel thermal/drift bias; warmup discarded.
- Verdicts require a **bootstrap 95% confidence interval excluding zero**;
  otherwise the result is `INCONCLUSIVE`, never "a win".
- Raw CSVs are machine-specific and gitignored; only scenario definitions,
  baselines and comparison JSON are committed.

---

## Honest limits

DayZ exposes a scripting API, not a renderer. Flux therefore cannot reach
GPU-driven rendering, true occlusion culling or material batching; those limits
are documented instead of faked. Anything requiring native access is out of
scope by design, as are visual downgrades and gameplay/network changes.

No module in this repository has a recorded in-game FPS delta yet. Until one
does, the project's headline claim is *"the analysis is verified; the runtime
wins are not."*

---

## Contributing

1. Read [`AGENTS.md`](AGENTS.md) — the non-negotiables: never invent an API,
   respect the client/server split, measure before claiming, state what did not
   run.
2. Pick one candidate. Create `experiments/<ID>.json` with
   `flux experiment create`.
3. Implement in a single `Flux_*` module behind a feature flag.
4. Pass `flux validate`. Record `COMPILED`, not `VERIFIED`.
5. Benchmark A/B and only then promote the status.

```powershell
# Regenerate the registry (read-only over vanilla)
python tools/analyzer/run_analyzer.py --root P:\scripts --out reports/analysis

# Compile gate
python tools/cli/flux_cli/main.py validate   # (or .\flux.cmd validate)

# Unit tests
python -m pytest tests -q
```

---

## License

MIT for Flux code. Vanilla DayZ assets and scripts remain © Bohemia Interactive
a.s. and are quoted only for citation. See [`LICENSE`](LICENSE).
