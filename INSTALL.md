# DayZ Flux tools: setup and measurement

Use Python 3.10+ from the repository root or extracted tools bundle. The analyzer,
profiler and benchmark need only the standard library. The bundle contains no
DayZ files, game modules, sample captures, PresentMon or Python runtime.

## Windows PowerShell

```powershell
$env:PYTHONPATH = "tools/profiler;tools/benchmark"
python tools/analyzer/run_analyzer.py --help
python -m flux_profiler --help
python -m flux_benchmark schedule --runs 3
```

For static analysis, substitute an authorized local script folder:

```powershell
python tools/analyzer/run_analyzer.py --root P:\scripts --out build/scan --no-docs
```

Keep the generated reports private: they can include paths and code excerpts.
In Flux's own source, the scheduler's time read enforces a budget; formatting
in FluxRegistry.Dump and FluxCounters.Dump is diagnostic. Do not remove
these operations solely because a rule flagged a loop.

## Controlled captures

Install the [PresentMon console application](https://github.com/GameTechDev/PresentMon/releases)
separately and point PRESENTMON_PATH to its executable. [Console options](https://github.com/GameTechDev/PresentMon/blob/main/README-ConsoleApplication.md).
Use one running DayZ client, the same scenario, route, build, resolution,
graphics settings, weather, population and background load throughout.
Only the tested code change differs between A and B. Record these controls
in a run log. Changing mods and reproducing the route are manual steps;
the tools do not control gameplay or change server settings.

Use a fresh folder per experiment. Three ABBA cycles mean 12 independent
captures, six per arm. Replace 01-A for each run in schedule order:
01-A, 02-B, 03-B, 04-A, 05-A, ..., 12-A. Start only when ready.

```powershell
$lab = "benchmarks/results/raw/city"
$run = "01-A"
python -m flux_profiler session --capture --name DayZ_x64.exe --duration 90 --warmup 5 --label $run --out "$lab/$run.json"
# After all twelve runs:
python -m flux_benchmark abba $lab --cycles 3 --scenario city --warmup 5
```

A failed capture can still generate a diagnostic JSON. ABBA rejects absent
frames, missing process RAM, inconsistent warmup or a longest duration more
than 5% above the shortest. It checks the file sequence, not the actual
game configuration. Never copy one capture into multiple slots.
Average FPS, 1% low (1000 divided by mean slowest 1% frame time), P95/P99
frame times in ms and peak sampled process working set in MiB are reported.
RAM covers the full capture including warmup, sampled about once a second;
short spikes may be missed. No static finding or synthetic run proves an FPS gain.

Existing CSV-only data can be analyzed without RAM:
```powershell
python -m flux_benchmark compare --a build/A --b build/B --warmup 5
```
Directories supply CSV files only. Individual profiler JSONs are also accepted.
Keep one process per file and use a consistent frame-time column across runs.

## Developer tests (full checkout)

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install "pytest>=8,<9"
.venv\Scripts\python -m pytest tests -q
```

Tests use synthetic inputs and mocked capture subprocesses, not a DayZ session.
