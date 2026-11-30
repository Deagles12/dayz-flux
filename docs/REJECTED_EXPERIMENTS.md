# Rejected and deferred experiments

## 2026-11-30 — Runtime feature acceptance deferred

- **Candidate:** accept any existing Flux optimization as beneficial.
- **Decision:** deferred; no captured baseline/control, runtime profile, or
  repeated A/B data is present.
- **Reason:** source-level plausibility and successful PBO packing are not
  performance evidence.
- **Status:** NOT_RUN, not a measured rejection.

## 2026-11-30 — Direct unmanaged game launch not attempted

- **Candidate:** start DayZDiag or retail executable directly from the agent
  shell for a smoke test.
- **Decision:** not attempted.
- **Reason:** the available `dayz-test-ingame` workflow requires a managed
  dayz-mcp launcher for DayZDiag and says retail is user-managed only; those
  lifecycle tools are unavailable in this session.
- **Status:** BLOCKED by launcher availability and workflow constraints, not an
  engine failure.

## 2026-11-30 — Reject the last committed Inventory helper as an optimization

- **Candidate:** `FluxInventorySnapshot` / `Flux_Inventory`.
- **Evidence:** `Capture` enumerates the full inventory and allocates a fresh
  array and map; the snapshot compares only classname counts and cannot detect
  replacement/swapping of same-class entities or location-only changes.
- **Decision:** keep the pre-existing worktree deletion. It has no verified
  consumer or evidence that it avoids more work than it adds.
- **Status:** REJECTED as a proposed optimization; no in-game result claimed.

## 2026-11-30 — Reject generic effect dedupe without a call-site policy

- **Candidate:** `FluxEffectGate` / `Flux_Effects`.
- **Evidence:** no vanilla call site uses it; a caller-defined key and cooldown
  can suppress visible effects and change cadence. The module also increments
  a global map-backed counter every frame.
- **Decision:** keep the pre-existing worktree deletion; do not gate vanilla
  effects globally.
- **Status:** REJECTED for general-purpose use; no runtime benchmark claimed.

## 2026-11-30 — Defer generic runtime/compatibility helper add-ons

- **Candidates:** `Flux_Runtime`, `Flux_Compatibility` from the last committed
  source.
- **Evidence:** they expose helpers/diagnostics but do not alter a measured
  client workload; runtime module increments a counter per frame. The exact
  validator passed, but compile success is not an optimization result.
- **Decision:** keep the pre-existing deletions and exclude them from the
  experimental PBO set.
- **Status:** DEFERRED/REJECTED as current optimization modules.
