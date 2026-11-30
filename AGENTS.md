# AGENTS.md — DayZ Flux agent contract

This file is the canonical entry point for any AI agent working on DayZ Flux.
`CLAUDE.md` / `.cursorrules` should point here. Read this before touching code.

## 0. What this project is

A measurement-first optimization platform for the DayZ **client**, targeting
DayZ 1.30 (verified build: `1.30.164.423`). It is not a cheat, not a shader
pack, and not a blind port of Minecraft mods.

**Prime directive:** the game should execute *less unnecessary work*, not render
less. Any change that reduces visible geometry, tactical effects (smoke, muzzle
flash, night darkness, fog), audio cues, or network behavior is out of scope.

## 1. The four non-negotiables

1. **Never invent an API.** Before writing a call, class, config key or `.p3d`
   selection, grep the vanilla tree (`P:\scripts\`) or a cited reference and
   record `path:line` in `docs/API_CAPABILITIES.md`. Confabulated APIs fail
   *silently* in Enforce Script.
2. **Respect the client/server split.** Decide which side owns each value before
   writing. Client-only modules must not assume server authority.
3. **Measurement beats belief.** No optimization may be marked `VERIFIED`
   without a recorded benchmark with a control run. A patch that merely
   compiles is `COMPILED`, not `VERIFIED`.
4. **Be honest about verification.** State *what* ran, *how*, and what did not.
   If the game could not be launched, the experiment is `BLOCKED` or
   `NOT_RUN`, never `VERIFIED`.

## 2. Environment (verified 2026-11-30)

| Resource | Path |
|---|---|
| DayZ client | `F:\Steam\steamapps\common\DayZ` (build 1.30.164.423) |
| DayZ Tools | `F:\Steam\steamapps\common\DayZ Tools` (AddonBuilder, Binarize, ObjectBuilder, …) |
| Project drive `P:` | `E:\codex\dayz-development\project-drive` (mounted via `subst P:`) |
| Vanilla scripts | `P:\scripts` (1_core … 5_mission) |
| Knowledge pack | `%USERPROFILE%\.agents\skills\dayz-modding-knowledge-pack` |
| Script validator | `E:\codex\dayz-development\.venv\Scripts\dayz-script-validator.exe` |
| Vanilla class index | `E:\codex\dayz-development\vanilla-index-1.30.164289.json` |

The `P:` drive is a `subst` mapping and may be absent after a reboot; the CLI
re-mounts/repairs it in `flux doctor`.

## 3. Required reading before changes

- `docs/PROJECT_STATE.md` — what is done, blocked, or rejected.
- `docs/ENGINE_KNOWLEDGE.md` — verified engine behavior with citations.
- `docs/API_CAPABILITIES.md` — confirmed vs unavailable APIs.
- `docs/DECISIONS.md` — why the architecture looks the way it does.
- `docs/NEXT_TASKS.md` — the current queue.
- `docs/OPTIMIZATION_CANDIDATES.md` — generated registry (do not hand-edit).

## 4. Workflow per candidate optimization

```
DISCOVERED → RESEARCHING → BASELINE_MEASURED → IMPLEMENTED → COMPILED
           → TESTED → VERIFIED            (or REJECTED / BLOCKED / INCONCLUSIVE)
```

One candidate per change. Never batch several unverified optimizations into one
commit. Each experiment gets `experiments/<ID>.json` with hypothesis, patch
summary, evidence, and status.

## 5. Build & validation gates

```powershell
# Static analysis of vanilla (regenerates docs/OPTIMIZATION_CANDIDATES.md)
python tools/analyzer/run_analyzer.py --root P:\scripts --out reports/analysis

# Compile gate for every src/* addon
python tools/cli/flux.py validate

# Unit tests for analyzer/benchmark logic
python -m pytest tests -q
```

`flux validate` wraps `dayz-script-validator` and MUST pass (exit 0) before a
module is called `COMPILED`. A passing validator means the script parses and
resolves against vanilla; it does **not** mean runtime behavior is correct.

## 6. Style

- Python: stdlib-only for shipped tools, type hints, `dataclasses`, no global
  mutable state. Tests use `pytest` but tools must run without it.
- Enforce Script: match vanilla naming (`m_` fields, `FLUX_` prefixes for
  globals), prefer `modded class` + `super` over full replacement, always guard
  client-only code with `GetGame().IsClient()` where relevant.
- Commits: imperative subject, body says what was measured and what was not.

## 7. Forbidden

- Editing files under `F:\Steam\...\DayZ` or `P:\` vanilla content.
- DLL injection, memory patching, engine hooks, BattlEye interaction.
- Publishing the mod or assets without explicit user approval.
- Presenting a heuristic finding as a confirmed bottleneck.

## 8. Durable memory

Every meaningful session updates `docs/PROJECT_STATE.md` and appends to
`docs/DECISIONS.md` when a choice is made. `docs/REJECTED_EXPERIMENTS.md`
records dead ends so they are not retried blindly. Treat these files as the
project's long-term memory; future agents rely on them.
