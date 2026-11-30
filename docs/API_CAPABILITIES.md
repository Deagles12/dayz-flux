# API capabilities and source evidence

Evidence basis: exact `F:\Steam\steamapps\common\DayZ\dta\scripts.pbo`
extraction for Steam build 27029119 / DayZ 1.30.164.423. Extracted source is
kept under ignored `build/vanilla-1.30.164423/scripts`; never edit it.

| Capability | Evidence | Status / boundary |
|---|---|---|
| `HandsPreview.UpdateInterval` override and widget lookup | `build/vanilla-1.30.164423/scripts/5_mission/gui/inventorynew/containeditems/handspreview.c:79-98` | Confirmed. Console additionally gates `Combine` / `Swap` visibility with `GetInput().IsEnabledMouseAndKeyboardEvenOnServer()`. Cache must preserve that condition. |
| `GetInput().IsEnabledMouseAndKeyboardEvenOnServer()` | `build/vanilla-1.30.164423/scripts/3_game/dayzgame.c:138,249` | Confirmed vanilla use on `g_Game`; the HandsPreview override preserves the console-only gate. Exact-source validator PASS confirms resolution in the experiment addon. |
| Notification fade child lookup | `build/vanilla-1.30.164423/scripts/3_game/client/notifications/notificationui.c:188-230` | Confirmed. Five lookups per still-fading timer widget per UI update. Invocation is only while a removed notification/voice widget is fading; not five lookups for every active notification. Runtime cost remains unmeasured. |
| Heat buffer HUD update | `build/vanilla-1.30.164423/scripts/5_mission/gui/ingamehudheatbuffer.c:65-156` | Confirmed client HUD path. Update reads player heat state and looks up stage widgets; experiment caches only stable widget references. No frame-time evidence yet. |
| `ConfigGetChildName` indexed enumeration | `build/vanilla-1.30.164423/scripts/4_world/classes/useractionscomponent/actions/continuous/actionskinning.c:272` | Enumeration depends on the loop index; hoisting the call changes semantics. Analyzer now reports this as informational `FLX-R033`, not critical repeated lookup. |
| `NotificationUI.Update` and `HandsPreview.UpdateInterval` | Same paths above | Both are Enforce `modded class` override surfaces and the current addon validator resolves them against this exact source. This establishes compile compatibility only, not runtime correctness. |
| `MissionGameplay.OnUpdate` | `build/vanilla-1.30.164423/scripts/5_mission/mission/missiongameplay.c` (see method body) | Frame path. Do not add global polling or extra frame work; cache candidates must first prove cost and lifecycle. |
| Rendering visibility, resolution LOD, proxy/material batching, HLOD, impostors, streaming, frustum/occlusion culling | No verified vanilla Enforce declaration/call site recorded | Unavailable / engine-owned unless a 1.30 declaration is found. Do not infer an API from other engines or mods. |
| DayZDiag managed lifecycle | No DayZ MCP launch tool is exposed in this session | Runtime test blocked in this session. Do not launch the executable directly to bypass the managed test workflow. |

Exact-source identity evidence is recorded in `reports/analysis/source-sync-27029119.json`.
This file records source/API observations, not runtime profiling results.
