# FluxLab experiment plan

## Current status

DayZDiag client: present. A compatible DayZDiag server binary and DayZ MCP test
launcher are not exposed. The installed dedicated server is retail; a Diag
client must not be tested against it. Its named Chernarus mission also contains
custom mission code and mod-specific folders, so it is not copied or described
as vanilla. A clean, independently verified vanilla mission is another
prerequisite. Consequently all runtime and benchmark steps are **BLOCKED /
NOT_RUN**. No launcher has been invoked in this preparation step.

## First candidate

Investigate `hud.heatbuffer_cache` first. Vanilla `IngameHudHeatBuffer.Update`
runs from the client HUD while the player is alive and performs a fixed set of
`FindAnyWidget` calls over the stage widgets each update. The Flux override
caches the stage references per root, but still performs array `Get`, null
checks, feature-flag checks (once per instance), and a per-root initial
allocation. The theoretical saved work is bounded by a handful of widget-tree
walks per update, so it is only a candidate pending EnProfiler evidence.

The hands preview cache is inventory-visible only and saves two tree walks per
inventory update. The notification cache applies only while notifications are
fading; it also allocates map entries. Both are lower-frequency candidates.

## Arms and schedule

1. A: vanilla client, copied official Chernarus mission, fresh client profile.
2. B: signed Flux_Core + Flux_UI; all Flux optimization flags empty/off.
3. C: same as B; enable only `hud.heatbuffer_cache` in the client profile.
4. For each scenario, warm 30 s and capture 120 s. Repeat five independent
   launches in balanced order (A-B-C, C-A-B, B-C-A, A-C-B, B-A-C).
5. Run the ordinary scene first. The inventory-open and object stress scenarios
   remain separate experiments and must not be blended with the heat-buffer
   candidate unless that UI is observable and the action is held identical.
6. Exclude menu/loading frames by capture timing and scene marker. Save raw
   PresentMon CSV, RPT/script logs, configuration hashes, and one-second system
   samples in `results/raw/<run-id>/`.
7. Use independent launch summaries as observations. Report Average FPS, 1%
   low, 0.1% low, P95/P99 frametime, stutters, process CPU/RAM, and GPU data
   only where tools provide them. EnProfiler per-method time/call counts require
   the in-game profiler UI/manual capture; absent output is NOT_RUN.
8. Accept only if C improves the relevant scenario relative to B across runs,
   confidence/dispersion is reported, and UI rebuild, death, respawn, reconnect,
   and vanilla fallback checks pass. Inventory lifecycle checks apply to the
   hands-preview candidate rather than the heat-buffer patch.

PresentMon 2.6.0 is available at
`D:\git\dayz-flux\build\tools\PresentMon-2.6.0-x64.exe`.
The `--process_name DayZDiag_x64.exe --timed 150 --output_file <csv>` options
are confirmed by the local binary's help. 30 s warmup should be handled by
starting capture after the scene settles (not by pretending the analyzer's
warmup filter resets hardware state). `flux-profiler frames` can analyze a CSV;
system sampling can be run separately. PresentMon's own overhead still needs a
paired capture/control check.

## Runtime prerequisite and user command

When a **matching Diag server binary** is installed, review its source/build
identity, copy it into neither game tree (launch from its official install),
verify that its `-server` mode is supported for this build, and create the
client/server wrappers using the tested local `dayz-test-ingame` argument
quoting. FluxLab's `serverDZ.cfg` keeps `verifySignatures=2` and `BattlEye=1`;
its PBOs are signed with a dedicated FluxLab key. Do not override either value
to make the current retail server accept a client.

The current environment has no exact safe one-command run because the Diag
server half and clean mission are absent. The precise unblock is to
install/restore the official DayZ 1.30.164.423 Diag server tooling, verify an
official clean mission, or expose its approved MCP launcher. Then the user
should start the compatible local Diag server using its documented
`-server -config=... -profiles=... -mission=... -mod=... -port=2322` arguments.
Only after that server is confirmed ready can the client be launched by the user
with:

```cmd
"F:\Steam\steamapps\common\DayZ\DayZDiag_x64.exe" "-mod=D:\git\dayz-flux\FluxLab\package\@Flux-Experimental" -connect=127.0.0.1 -port=2322 "-profiles=D:\git\dayz-flux\FluxLab\profiles\client" -name=FluxLab -window -x=1920 -y=1080
```

Do not execute that line until a compatible Diag server has been independently
started on 127.0.0.1:2322 and the launch/profile arguments have been approved
for the manual user-driven run. For A (vanilla), omit `-mod`; B and C use the
same signed package. PresentMon can then capture the process for 150 seconds
after 30 seconds of warm-up, with the user keeping DayZ in the foreground.

## Stress scenario boundary

No stress addon has been added to production Flux. A first load test can use
deterministic mission-generated objects only after exact build APIs and
server/client ownership are checked. Do not hand-spawn hundreds of entities
until object creation, replication, cleanup, and mission timing are verified.
The current session has no runtime or EnProfiler access, so scaling, UI churn,
and long-inventory scenarios are not yet validated.
