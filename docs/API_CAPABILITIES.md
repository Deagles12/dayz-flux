# API capabilities and source evidence

Evidence basis: `P:\scripts` on 2026-11-30. This tree is **not byte-equivalent**
to the installed `scripts.pbo` (validator found 96 differing and 3 missing
files); re-check every entry against an exact-build extraction before shipping.

| Capability | Evidence | Status / boundary |
|---|---|---|
| Notification child lookup via `FindAnyWidget` | `P:\scripts\3_Game\client\notifications\notificationui.c:203-207` | Confirmed in WorkDrive tree inside `NotificationUI.Update`; repeated tree lookup is not proof of material frame-time cost. |
| Notification update override | `P:\scripts\3_Game\client\notifications\notificationui.c:188-230` (`NotificationUI.Update`; candidate `FLX-R010`) | Class/method exists in tree; exact body and override compatibility require installed-build source check. |
| Mission frame update hook | `P:\scripts\5_Mission\mission\missiongameplay.c:287` (`MissionGameplay.OnUpdate`; candidate `FLX-R032`) | Candidate surface exists. Invocation frequency is frame-level when mission is active; do not add platform-wide work there without a measured need. |
| Config tree traversal calls | `P:\scripts\4_World\classes\useractionscomponent\actions\continuous\actionskinning.c:272` (`ConfigGetChildName`) | Confirmed call site; loop-bound count from analyzer is static, not observed runtime count. |
| Addon entry points and script module declarations | `src/Flux_Core/config.cpp`, `src/Flux_UI/config.cpp` | Confirmed in project, not vanilla API evidence. |
| DayZ render visibility/LOD/culling/batching/streaming control from Enforce Script | No verified declaration/call site recorded | **Unavailable / unproven**. Do not implement or claim such control until a matching vanilla API is located. |
| DayZDiag managed launch lifecycle | No dayz-mcp launch tool available in this session | **Unavailable in this session**; do not shell-launch around the required lifecycle. |

This file records only a small set of source observations made during the
environment repair. It is not the completed API/call-graph audit for all 72
P0/P1 findings.
