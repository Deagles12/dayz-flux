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
