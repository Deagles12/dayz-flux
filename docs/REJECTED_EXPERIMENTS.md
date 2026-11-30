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
