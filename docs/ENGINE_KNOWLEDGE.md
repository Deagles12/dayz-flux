# Verified engine knowledge

Updated: 2026-11-30. Target declared by this repository: DayZ 1.30.164.423.

## Environment evidence

- `P:\scripts` exists and has 3,056 `.c` files; analyzer parsed 3,057 files
  on its latest complete run (including its supported source extensions).
- The installed game is under `F:\Steam\steamapps\common\DayZ`.
- Validator comparison reports 3,059 source members in the installed
  `dta\scripts.pbo`, with 96 differing from `P:\scripts` and 3 absent from the
  WorkDrive tree. Therefore `P:\scripts` cannot currently certify exact
  compatibility with the installed executable.
- AddonBuilder successfully produced PBO files for the two addon directories
  present in the current worktree. Packing success alone says nothing about
  runtime loading or frame-time impact.

## Performance evidence

No DayZDiag/EnProfiler/PresentMon capture was made in this session. No FPS,
frametime percentile, CPU/GPU time, RAM/VRAM, method timing, call count, or
stutter-rate result is available. Treat all optimization candidates as
unmeasured. Static complexity and analyzer score do not establish execution
frequency or cost.

## Modding boundary

Only APIs backed by the matching vanilla source and recorded in
`API_CAPABILITIES.md` may be used for implementation. Engine-side rendering
systems must not be presumed controllable by Enforce Script. No DLL injection,
executable patching, BattlEye interaction, or reduction in visible/tactical
content is permitted by the project contract.
