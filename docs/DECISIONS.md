# Decisions

## 2026-11-30 — Keep runtime claims unverified until managed captures exist

The system has no discoverable PresentMon and the required managed DayZ test
launcher is unavailable in this session. The installed test workflow disallows
an agent-shell DayZDiag launch and treats retail launch as manual/user-managed.
Therefore no runtime test was attempted, no performance result was invented,
and all optimization claims remain NOT_RUN/BLOCKED.

## 2026-11-30 — Do not commit pre-existing worktree edits

The checkout began with 38 modified/deleted paths and two untracked UI scripts,
including deletion of four addon trees. Their intent and ownership are unknown.
They remain untouched and unstaged. A task commit must not accidentally absorb
those unrelated changes.

## 2026-11-30 — Do not use analyzer priority as performance evidence

P0/P1 bands are heuristic triage signals. The audit must establish full class
behavior, callers, client/server side, real invocation frequency, patchability,
and measured cost before any optimization is selected.

## 2026-11-30 — Use the installed scripts.pbo as the compatibility source

The WorkDrive P: scripts contain 94 code-token differences and omit 3 files
from the installed 1.30.164.423 PBO. The installed PBO is the target; its source
is extracted only into ignored build output, and no vanilla files are changed.

## 2026-11-30 — Keep the three UI caches opt-in

Notification, hands preview, and heat buffer widget caches are source-level
experiments only. They compile and package, but there is no runtime A/B result.
Unknown flags now default off; vanilla `super` fallback remains the control.

## 2026-11-30 — Leave the four deleted helper add-ons out of the build

The last committed versions compile against the exact source but do not patch a
vanilla workload to reduce it. Inventory snapshots traverse and allocate,
effect dedupe can alter visual cadence, and helper module counters add frame
work. Their benefit is unproven, so the existing worktree deletions are kept.

## 2026-11-30 — Keep runtime launch blocked without a compatible Diag server

The test skill allows unmanaged launch only with explicit user authorization,
and says not to launch DayZDiag from the agent shell. No managed DayZ MCP tool
is exposed. The installed server tree contains only the retail server binary
and its personal config sets `verifySignatures=0` and `BattlEye=0`; neither is
acceptable for FluxLab. Prepared an isolated lab plan instead, retaining
signature verification and BattlEye. Do not claim any runtime or benchmark
result until a matching Diag server is available and a user or managed launcher
starts the run.
