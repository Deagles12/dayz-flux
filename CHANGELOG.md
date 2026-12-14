# Changelog

All notable changes to DayZ Flux are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), SemVer.

## [Unreleased]

- Detect nested loops from block ancestry and require calls for ConfigGet findings.
- Respect analyzer --no-docs for both generated registries.
- Use PresentMon console timed capture flags and reject stale or failed captures.
- Exclude nonfinite frame times, reject exhausted warmup and stop guessing arbitrary millisecond columns.
- Compare numbered ABBA sessions with matched duration, P95/P99, FPS lows and process RAM.
- Add Windows/Linux tool tests. No gameplay changes or measured DayZ speedup.

## [0.1.0] - 2026-11-30

### Added
- Environment discovery and verification report (`docs/PROJECT_STATE.md`).
- Static Enforce Script analyzer (`tools/analyzer/flux_analyzer`) with a
  real lexer, block tree, class/method model, 20+ hot-path detectors and
  JSON/CSV/Markdown export.
- Deterministic candidate registry with priority scoring.
- Vanilla API capability map grounded in `P:` source citations.
- External profiler + benchmark harness scaffolding (`tools/profiler`,
  `tools/benchmark`) with percentile/statistics implementation.
- `flux` CLI dispatcher (doctor, research, analyze, candidates, benchmark,
  build, validate, report, status).
- Flux Core / Runtime / Inventory / UI experimental Enforce modules that
  pass `dayz-script-validator`.
- Initial engine architecture map and external-project research notes.

### Verified
- Vanilla tree: 3,057 script files, 443,318 lines, DayZ 1.30.164.423.
- `dayz-script-validator` PASS/FAIL gate wired into `flux validate`.

### Not yet verified (see ROADMAP)
- In-game FPS deltas for any module (no measured baseline was run in this
  environment; all runtime claims are explicitly NOT_RUN).
