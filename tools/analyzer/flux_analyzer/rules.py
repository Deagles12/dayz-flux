"""Hot-path detectors.

Each rule is a *heuristic* over the block tree. Detection of the API symbol is
source-confirmed (the symbol exists in vanilla); the claim that the pattern is a
bottleneck is explicitly a hypothesis that must be measured at runtime.

Rules never claim a performance win. They produce candidates.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Optional

from .parser import (
    FRAME_METHOD_NAMES,
    ClassInfo,
    MethodInfo,
    ParsedFile,
    enclosing_loops,
    innermost_loop,
    token_slice,
)
from .lexer import Token

# ---------------------------------------------------------------------------
# Rule catalogue
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RuleMeta:
    rule_id: str
    name: str
    category: str          # runtime | memory | inventory | ui | effects | audio | architecture
    severity: str          # critical | high | medium | low | info
    confidence: str        # heuristics still require runtime confirmation
    impact: int            # 1..10, expected relative cost of the work saved
    effort: int            # 1..3
    risk: int              # 1..3
    description: str
    suggestion: str
    runtime_check: str
    evidence: str = "vanilla source + block containment (heuristic)"


RULES: dict[str, RuleMeta] = {}


def _r(meta: RuleMeta) -> RuleMeta:
    RULES[meta.rule_id] = meta
    return meta


R_GETGAME_LOOP = _r(RuleMeta(
    "FLX-R001", "GetGame() resolved inside a loop", "runtime", "high", "heuristic",
    5, 1, 1,
    "The global game singleton is fetched again for every loop iteration instead of once per method.",
    "Cache `Game g = GetGame();` (or `g_Game`) before the loop and reuse it.",
    "Count GetGame() calls per frame via EnProfiler.GetCountOfFunc on the owning method and diff A/B.",
))
R_GETPLAYER_LOOP = _r(RuleMeta(
    "FLX-R002", "GetPlayer() inside a loop", "runtime", "high", "heuristic",
    6, 1, 1,
    "Locating the local player walks the game graph; doing it per iteration multiplies that cost.",
    "Resolve the player once before the loop; skip the loop when it is null.",
    "Profile the method with EnProfiler; A/B with player resolved once.",
))
R_CONFIG_LOOP = _r(RuleMeta(
    "FLX-R003", "Config lookup inside a loop", "runtime", "critical", "heuristic",
    8, 1, 1,
    "ConfigGet* performs a config-tree traversal and string compare per call. Inside a loop this is a classic hot spot.",
    "Resolve the value once outside the loop, or cache it by classname in FluxConfigCache.",
    "Measure EnProfiler time for the method; config reads should drop to one per call.",
))
R_CONFIG_CHILD_ENUM_LOOP = _r(RuleMeta(
    "FLX-R033", "Config child enumeration inside a loop", "runtime", "info", "heuristic",
    1, 2, 1,
    "ConfigGetChildName commonly enumerates children by the current loop index; the call cannot be hoisted without changing the algorithm.",
    "Treat this as expected enumeration. Cache a completed child list only if profiling proves this caller repeats the same traversal.",
    "Measure caller frequency and child count in the actual scenario; this static pattern alone does not establish a bottleneck.",
))
R_ALLOC_LOOP = _r(RuleMeta(
    "FLX-R004", "Container allocated per loop iteration", "memory", "high", "heuristic",
    7, 2, 1,
    "`new array/map/set` inside a loop creates and discards a managed container every iteration, driving GC pressure and 1% low spikes.",
    "Move the allocation outside the loop and Clear() it, or use a pooled buffer from FluxMemory.",
    "Track allocation counts with EnProfiler.GetAllocationsPerClass around the method.",
))
R_NEW_FRAME = _r(RuleMeta(
    "FLX-R005", "Allocation in a per-frame method", "memory", "high", "heuristic",
    6, 2, 2,
    "A managed object is constructed in a method the engine calls every frame or tick.",
    "Allocate once in the constructor / OnRPC and reuse; implement dirty-state instead of rebuild.",
    "EnProfiler allocation delta per second, A/B over 60 s idle.",
))
R_FORMAT_LOOP = _r(RuleMeta(
    "FLX-R006", "string.Format inside a loop", "runtime", "medium", "heuristic",
    4, 1, 1,
    "String formatting allocates intermediate strings on every iteration.",
    "Format once when inputs change, or build the string outside the loop.",
    "Allocation counters around the call site.",
))
R_NESTED_LOOPS = _r(RuleMeta(
    "FLX-R007", "Nested loops (O(n^2) candidate)", "runtime", "high", "heuristic",
    7, 3, 2,
    "A loop is nested inside another loop. Cost is multiplicative in collection size.",
    "Index one side once (map keyed by classname/position), or early-out with a spatial/ID lookup.",
    "Instrument iteration counts; measure with a populated world.",
))
R_SPATIAL_LOOP = _r(RuleMeta(
    "FLX-R008", "Spatial query inside a loop", "runtime", "critical", "heuristic",
    9, 3, 2,
    "GetObjectsAtPosition* intersects world spatial structures and returns arrays; looping it compounds native cost and allocations.",
    "Do one query outside the loop and filter results, or replace with a native event/cached set.",
    "Frame time + allocation count during the scenario that exercises this path.",
))
R_RAYCAST_LOOP = _r(RuleMeta(
    "FLX-R009", "Raycast inside a loop or frame path", "runtime", "high", "heuristic",
    7, 2, 2,
    "Raycasts are native physics queries; repeating them per iteration or per frame is costly.",
    "Batch into one ray, cache the hit for the frame, or gate on an event.",
    "Measure frame time with/without the raycast.",
))
R_FINDWIDGET_FRAME = _r(RuleMeta(
    "FLX-R010", "FindAnyWidget in a per-frame method", "ui", "high", "heuristic",
    6, 1, 1,
    "Widget lookup by name walks the widget tree; doing it every frame duplicates work.",
    "Cache the widget reference when the layout is created and invalidate on rebuild.",
    "Count FindAnyWidget calls per frame; expect a constant drop.",
))
R_WIDGET_CREATE_FRAME = _r(RuleMeta(
    "FLX-R011", "Widget creation/lookup in a per-frame method", "ui", "critical", "heuristic",
    8, 2, 2,
    "CreateWidgets/CreateWidget/GetWidget allocate or resolve widgets during the frame loop.",
    "Create the layout once (OnInit/SetLayout) and only mutate it afterwards.",
    "Widget count and frame time delta.",
))
R_WIDGET_MUTATE_FRAME = _r(RuleMeta(
    "FLX-R012", "Unconditional widget mutation in a per-frame method", "ui", "medium", "heuristic",
    3, 1, 1,
    "SetText/SetColor/Show/Hide are applied every frame even when the value did not change, causing layout invalidation. Calls already inside an `if` are not flagged.",
    "Store the last applied value and skip the call when it is identical (FluxUI idempotent apply).",
    "Compare widget update counts and UI-thread frame time.",
))
R_CALLLATER_FRAME = _r(RuleMeta(
    "FLX-R013", "CallLater scheduled from a per-frame method", "runtime", "high", "heuristic",
    5, 1, 2,
    "Scheduling a callback every frame can accumulate duplicate queue entries unless guarded.",
    "Guard with a pending flag, or use a single repeating CallLater registered once.",
    "Inspect ScriptCallQueue size; verify callbacks fire once per interval.",
))
R_UNBOUNDED_CACHE = _r(RuleMeta(
    "FLX-R014", "Static container grows without eviction", "memory", "high", "heuristic",
    6, 2, 2,
    "A static map/array is written to but the class never removes or clears entries; in a long session this grows without bound.",
    "Bound the cache by size/age, or clear on mission end; expose a reset in FluxMemory.",
    "Long-session RSS/script allocations; heap growth over 30+ minutes.",
))
R_GETGAME_REPEAT = _r(RuleMeta(
    "FLX-R015", "Repeated GetGame() in one method", "runtime", "medium", "heuristic",
    3, 1, 1,
    "The singleton is fetched many times in a single method instead of once.",
    "Cache `Game g = GetGame();` at the top of the method.",
    "EnProfiler count of GetGame in the method.",
))
R_GETPLAYER_REPEAT = _r(RuleMeta(
    "FLX-R016", "Repeated GetPlayer() in one method", "runtime", "medium", "heuristic",
    4, 1, 1,
    "Player lookup is repeated within one method.",
    "Resolve the player once and reuse the local variable.",
    "EnProfiler count per frame.",
))
R_EFFECT_FRAME = _r(RuleMeta(
    "FLX-R017", "Effect creation in a per-frame method", "effects", "critical", "heuristic",
    8, 2, 3,
    "Creating/playing a particle or sound effect every frame can spawn duplicates and leak effect objects.",
    "Gate creation on a state transition and reuse the returned Effect handle; verify lifecycle.",
    "Effect instance count and frame time; confirm no visual regression.",
))
R_EFFECT_LOOP = _r(RuleMeta(
    "FLX-R018", "Effect creation inside a loop", "effects", "high", "heuristic",
    7, 2, 3,
    "Effect objects created per loop iteration multiply particle/sound instances.",
    "Hoist creation out of the loop or batch via a single PlayInWorld call.",
    "Effect count, visual equivalence capture.",
))
R_SOUND_LOOP = _r(RuleMeta(
    "FLX-R019", "Sound playback inside a loop", "audio", "high", "heuristic",
    6, 2, 3,
    "PlaySound/EffectSound per iteration stacks overlapping voices and allocations.",
    "Play once per event; let the engine handle distance falloff.",
    "Voice count and audio thread cost; verify audibility unchanged.",
))
R_INVENTORY_FRAME = _r(RuleMeta(
    "FLX-R020", "Inventory enumeration in a per-frame path", "inventory", "critical", "heuristic",
    8, 3, 3,
    "Walking inventory/cargo containers every frame is O(items) and allocates result collections.",
    "Drive updates from inventory events (OnInventoryUpdated) and dirty flags instead of polling.",
    "Item count vs frame time; open a full container and A/B.",
))
R_INVENTORY_LOOP = _r(RuleMeta(
    "FLX-R021", "Inventory enumeration inside a loop", "inventory", "high", "heuristic",
    7, 3, 3,
    "Enumerating inventory items per loop iteration multiplies traversal cost.",
    "Enumerate once, index by classname, or listen to updates.",
    "Profile with a full inventory scenario.",
))
R_TERRAIN_LOOP = _r(RuleMeta(
    "FLX-R022", "Terrain height query in a loop", "runtime", "medium", "heuristic",
    4, 2, 1,
    "Terrain/surface sampling is a native query; per-iteration calls add up.",
    "Sample once per position or cache per grid cell.",
    "Measure in a vegetation-heavy scenario.",
))
R_FINDMENU_FRAME = _r(RuleMeta(
    "FLX-R023", "Menu lookup in a per-frame method", "ui", "medium", "heuristic",
    4, 1, 1,
    "FindMenu walks the menu registry every frame when the menu reference could be stored.",
    "Cache menu references and clear them on menu close.",
    "Menu lookup count per frame.",
))
R_CONFIG_REPEAT = _r(RuleMeta(
    "FLX-R024", "Repeated config getters in one method", "runtime", "medium", "heuristic",
    4, 1, 1,
    "Multiple config reads in one method that could be cached by classname.",
    "Route through FluxConfigCache with invalidation on world/mission change.",
    "Config read count and frame time.",
))
R_DAYZGAME_REPEAT = _r(RuleMeta(
    "FLX-R025", "Repeated GetDayZGame()/g_Game access", "runtime", "low", "heuristic",
    2, 1, 1,
    "Repeated global game access in one method.",
    "Cache the game reference locally.",
    "EnProfiler count.",
))
R_FOREACH_ITEMS_FRAME = _r(RuleMeta(
    "FLX-R026", "foreach over item/object collection in a frame path", "inventory", "high", "heuristic",
    7, 2, 3,
    "Iterating all items/objects per frame is bounded only by world density.",
    "Maintain a dirty subset or subscribe to change events.",
    "Populated-container scenario; item count vs frame time.",
))
R_ADDCHILD_FRAME = _r(RuleMeta(
    "FLX-R027", "AddChild/RemoveChild in a per-frame method", "ui", "high", "heuristic",
    5, 2, 2,
    "Reparenting widgets every frame forces layout recalculation.",
    "Reparent only on structural change.",
    "Layout invalidation count and frame time.",
))
R_GETCONFIG_LOOP = _r(RuleMeta(
    "FLX-R028", "GetGame().GetConfig() inside a loop", "runtime", "high", "heuristic",
    6, 1, 1,
    "Resolving the config root per iteration is redundant.",
    "Resolve the config root once before the loop.",
    "Config traversal count.",
))
R_CALLLATER_LEAK = _r(RuleMeta(
    "FLX-R029", "Repeating timer never removed", "memory", "high", "heuristic",
    5, 2, 3,
    "The class schedules a repeating CallLater but never calls Remove/Clear, so it survives teardown.",
    "Store the callback and remove it in OnMissionFinish/Destroy.",
    "Verify the timer stops after mission end; no growth across restarts.",
))
R_NEW_OBJECT_LOOP = _r(RuleMeta(
    "FLX-R030", "Object allocation per loop iteration", "memory", "medium", "heuristic",
    5, 2, 2,
    "`new` of a non-container object inside a loop creates garbage and may leak if not deleted.",
    "Reuse one instance or move allocation out of the loop.",
    "Allocation delta and leak check over time.",
))
R_GETOBJECTS_ANY = _r(RuleMeta(
    "FLX-R031", "Broad object query outside a loop", "runtime", "low", "heuristic",
    3, 2, 2,
    "A broad world query is used but not in a loop; still worth knowing for frame budget.",
    "Confirm it is event-driven, not polled.",
    "Frequency measurement.",
))
R_UPDATE_OVERRIDE = _r(RuleMeta(
    "FLX-R032", "Per-frame override present", "architecture", "info", "source-confirmed",
    1, 1, 1,
    "The class overrides a per-frame engine method. Not a bug; it is the surface Flux targets.",
    "Audit the body for the rules above; consider moving to an event.",
    "Count invocations per frame.",
))


# ---------------------------------------------------------------------------
# Findings
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class Finding:
    rule_id: str
    rule_name: str
    category: str
    severity: str
    confidence: str
    impact: int
    effort: int
    risk: int
    file: str
    rel_path: str
    line: int
    class_name: str
    method_name: str
    side: str
    module: str
    count: int
    description: str
    current_code: str
    suggestion: str
    runtime_check: str
    evidence: str
    in_loop: bool = False
    in_frame: bool = False
    cold_path: bool = False
    id: str = ""

    @property
    def location(self) -> str:
        cls = f"{self.class_name}::" if self.class_name else ""
        return f"{self.rel_path}:{self.line} ({cls}{self.method_name})"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

CONTAINER_TYPES = {
    "array", "map", "set", "TStringArray", "TIntArray", "TFloatArray",
    "TBoolArray", "TVectorArray", "TTypenameArray", "Param", "ScriptRPC",
    "ScriptInputUserData", "SyncData",
}

SPATIAL_FUNCS = {
    "GetObjectsAtPosition", "GetObjectsAtPosition3D", "GetEntitiesAtPosition",
    "GetNearestObject", "GetNearestObjects", "GetObjectsInBox", "GetObjectAt",
}

RAYCAST_FUNCS = {"RaycastRV", "Raycast", "RaycastBullet", "RaycastRVProxy"}

WIDGET_CREATE = {"CreateWidgets", "CreateWidget", "GetWidget"}
WIDGET_MUTATE = {"SetText", "SetColor", "SetAlpha", "Show", "Hide", "SetPos", "SetSize",
                 "SetTextEx", "SetImage"}
WIDGET_PARENT = {"AddChild", "RemoveChild"}

EFFECT_PLAY = {"PlayInWorld", "PlayOnObject", "PlayLocal", "Play", "CreateParticle"}
INVENTORY_ENUM = {"EnumerateInventory", "GetInventory", "GetItemInHands", "GetItems",
                  "GetObjects", "GetCargoItems", "GetAttachmentItems"}
TERRAIN_FUNCS = {"GetTerrainHeight", "GetSurfaceHeight", "GetClosestObject", "SurfaceY"}

FRAME_NAMES = FRAME_METHOD_NAMES

# Methods that run once (or very rarely). A config loop inside `LoadFromCfg` is
# still worth knowing, but it must not outrank a loop in a per-frame path.
COLD_PREFIXES = (
    "Init", "Load", "Setup", "Prepare", "Build", "Parse", "Generate", "Register",
    "Construct", "Compile", "Validate", "Dump", "OnStore", "OnDebug", "OnInit",
    "OnMissionStart", "OnMissionFinish", "CreateConfig",
)


def _is_cold_path(name: str) -> bool:
    return name.startswith(COLD_PREFIXES)


def _method_tokens(parsed: ParsedFile, method: MethodInfo) -> list[Token]:
    return token_slice(parsed, method.block)


def _first_line(parsed: ParsedFile, line: int) -> str:
    if 1 <= line <= len(parsed.lines):
        return parsed.lines[line - 1].strip()[:200]
    return ""


def _mk(rule: RuleMeta, parsed: ParsedFile, method: MethodInfo, line: int, count: int,
        in_loop: bool, *, description: str = "", suggestion: str = "",
        runtime_check: str = "", current_code: str = "") -> Finding:
    return Finding(
        rule_id=rule.rule_id,
        rule_name=rule.name,
        category=rule.category,
        severity=rule.severity,
        confidence=rule.confidence,
        impact=rule.impact,
        effort=rule.effort,
        risk=rule.risk,
        file=parsed.path,
        rel_path=parsed.rel_path,
        line=line,
        class_name=method.class_name,
        method_name=method.name,
        side=parsed.side,
        module=parsed.module,
        count=count,
        description=description or rule.description,
        current_code=current_code or _first_line(parsed, line),
        suggestion=suggestion or rule.suggestion,
        runtime_check=runtime_check or rule.runtime_check,
        evidence=rule.evidence,
        in_loop=in_loop,
        in_frame=method.name in FRAME_NAMES,
        cold_path=_is_cold_path(method.name) or method.name == method.class_name,
    )


def _in_any_loop(method: MethodInfo, line: int) -> bool:
    return bool(enclosing_loops(method, line))


def _in_branch(method: MethodInfo, line: int) -> bool:
    return any(b.start_line <= line <= b.end_line for b in method.block.descendants("branch"))


def _seq(tokens: list[Token], pattern: tuple[str, ...]) -> list[int]:
    """Indices where an exact token-text sequence starts."""
    out: list[int] = []
    m = len(pattern)
    for i in range(0, len(tokens) - m + 1):
        if all(tokens[i + j].text == pattern[j] for j in range(m)):
            out.append(i)
    return out


def _ident_calls(tokens: list[Token], name: str) -> list[int]:
    """Indices of `name` immediately followed by `(`."""
    return [
        i for i, t in enumerate(tokens)
        if t.text == name and i + 1 < len(tokens) and tokens[i + 1].text == "("
    ]


def _is_call(tokens: list[Token], i: int) -> bool:
    return i + 1 < len(tokens) and tokens[i + 1].text == "("


# ---------------------------------------------------------------------------
# Per-method detection
# ---------------------------------------------------------------------------

def detect_method(parsed: ParsedFile, method: MethodInfo) -> list[Finding]:
    findings: list[Finding] = []
    tokens = _method_tokens(parsed, method)
    if not tokens:
        return findings
    frame = method.name in FRAME_NAMES

    # ---- Config lookups in loops (strongest static signal) -----------------
    cfg_hits = [t.line for i, t in enumerate(tokens)
                if t.text.startswith("ConfigGet") and t.text != "ConfigGetChildName"
                and _is_call(tokens, i)]
    cfg_loop = [ln for ln in cfg_hits if _in_any_loop(method, ln)]
    if cfg_loop:
        findings.append(_mk(R_CONFIG_LOOP, parsed, method, cfg_loop[0], len(cfg_loop), True))

    cfg_child_enum_loop = sorted({tokens[i].line for i in _ident_calls(tokens, "ConfigGetChildName")
                                  if _in_any_loop(method, tokens[i].line)})
    if cfg_child_enum_loop:
        findings.append(_mk(R_CONFIG_CHILD_ENUM_LOOP, parsed, method,
                            cfg_child_enum_loop[0], len(cfg_child_enum_loop), True))

    # ---- GetGame inside loops ---------------------------------------------
    gg = _ident_calls(tokens, "GetGame")
    gg_loop = [tokens[i].line for i in gg if _in_any_loop(method, tokens[i].line)]
    if gg_loop:
        findings.append(_mk(R_GETGAME_LOOP, parsed, method, gg_loop[0], len(gg_loop), True))

    # ---- GetPlayer inside loops -------------------------------------------
    player_hits: list[int] = []
    for seq in (("GetGame", "(", ")", ".", "GetPlayer", "(", ")"), ("GetPlayer", "(")):
        for i in _seq(tokens, seq):
            player_hits.append(tokens[i].line)
    player_hits = sorted(set(player_hits))
    player_loop = [ln for ln in player_hits if _in_any_loop(method, ln)]
    if player_loop:
        findings.append(_mk(R_GETPLAYER_LOOP, parsed, method, player_loop[0], len(player_loop), True))

    # ---- Config root in loop ----------------------------------------------
    cfgroot = _seq(tokens, ("GetGame", "(", ")", ".", "GetConfig", "(", ")"))
    cfgroot_loop = [tokens[i].line for i in cfgroot if _in_any_loop(method, tokens[i].line)]
    if cfgroot_loop:
        findings.append(_mk(R_GETCONFIG_LOOP, parsed, method, cfgroot_loop[0], len(cfgroot_loop), True))

    # ---- Allocations -------------------------------------------------------
    alloc_loop: list[int] = []
    alloc_frame_line: Optional[int] = None
    new_obj_loop: list[int] = []
    for i, t in enumerate(tokens):
        if t.text != "new":
            continue
        nxt = tokens[i + 1] if i + 1 < len(tokens) else None
        if nxt is None or nxt.kind != "ident":
            continue
        if nxt.text in CONTAINER_TYPES:
            if _in_any_loop(method, t.line):
                alloc_loop.append(t.line)
            elif frame:
                alloc_frame_line = alloc_frame_line or t.line
        else:
            if _in_any_loop(method, t.line):
                new_obj_loop.append(t.line)

    if alloc_loop:
        findings.append(_mk(R_ALLOC_LOOP, parsed, method, alloc_loop[0], len(alloc_loop), True))
    if alloc_frame_line is not None:
        findings.append(_mk(R_NEW_FRAME, parsed, method, alloc_frame_line, 1, False))
    if new_obj_loop:
        findings.append(_mk(R_NEW_OBJECT_LOOP, parsed, method, new_obj_loop[0], len(new_obj_loop), True))

    # ---- string.Format in loop --------------------------------------------
    fmt = _seq(tokens, ("string", ".", "Format", "(")) + _seq(tokens, ("String", ".", "Format", "("))
    fmt_lines = sorted({tokens[i].line for i in fmt if _in_any_loop(method, tokens[i].line)})
    if fmt_lines:
        findings.append(_mk(R_FORMAT_LOOP, parsed, method, fmt_lines[0], len(fmt_lines), True))

    # ---- Nested loops ------------------------------------------------------
    loops = list(method.block.descendants("loop"))
    # Shared opening/closing lines do not imply block containment.
    nested = [b for b in loops if b.nearest("loop") is not None]
    if nested:
        inner = min(nested, key=lambda b: b.start_line)
        findings.append(_mk(R_NESTED_LOOPS, parsed, method, inner.start_line, len(nested), True))

    # ---- Native spatial / raycast -----------------------------------------
    spatial_lines = sorted({
        tokens[i].line for i, t in enumerate(tokens)
        if t.text in SPATIAL_FUNCS and _is_call(tokens, i)
        and (_in_any_loop(method, t.line) or frame)
    })
    if spatial_lines:
        in_loop = any(_in_any_loop(method, ln) for ln in spatial_lines)
        findings.append(_mk(R_SPATIAL_LOOP, parsed, method, spatial_lines[0],
                            len(spatial_lines), in_loop))

    ray_lines = sorted({
        tokens[i].line for i, t in enumerate(tokens)
        if t.text in RAYCAST_FUNCS and _is_call(tokens, i)
        and (_in_any_loop(method, t.line) or frame)
    })
    if ray_lines:
        in_loop = any(_in_any_loop(method, ln) for ln in ray_lines)
        findings.append(_mk(R_RAYCAST_LOOP, parsed, method, ray_lines[0], len(ray_lines), in_loop))

    # ---- Broad query outside loops (info) ---------------------------------
    any_spatial = [t.line for i, t in enumerate(tokens)
                   if t.text in SPATIAL_FUNCS and _is_call(tokens, i)]
    if any_spatial and not spatial_lines:
        findings.append(_mk(R_GETOBJECTS_ANY, parsed, method, any_spatial[0], len(any_spatial), False))

    # ---- Widget work -------------------------------------------------------
    if frame:
        fw = sorted({tokens[i].line for i, t in enumerate(tokens)
                     if t.text == "FindAnyWidget" and _is_call(tokens, i)})
        if fw:
            findings.append(_mk(R_FINDWIDGET_FRAME, parsed, method, fw[0], len(fw), False))

        wc = sorted({tokens[i].line for i, t in enumerate(tokens)
                     if t.text in WIDGET_CREATE and _is_call(tokens, i)})
        if wc:
            findings.append(_mk(R_WIDGET_CREATE_FRAME, parsed, method, wc[0], len(wc), False))

        wm = sorted({tokens[i].line for i, t in enumerate(tokens)
                     if t.text in WIDGET_MUTATE and _is_call(tokens, i)
                     and not _in_branch(method, t.line)})
        if wm:
            findings.append(_mk(R_WIDGET_MUTATE_FRAME, parsed, method, wm[0], len(wm), False))

        ac = sorted({tokens[i].line for i, t in enumerate(tokens)
                     if t.text in WIDGET_PARENT and _is_call(tokens, i)})
        if ac:
            findings.append(_mk(R_ADDCHILD_FRAME, parsed, method, ac[0], len(ac), False))

        fm = sorted({tokens[i].line for i, t in enumerate(tokens)
                     if t.text == "FindMenu" and _is_call(tokens, i)})
        if fm:
            findings.append(_mk(R_FINDMENU_FRAME, parsed, method, fm[0], len(fm), False))

    # ---- CallLater in frame path ------------------------------------------
    if frame:
        cl = sorted({tokens[i].line for i, t in enumerate(tokens)
                     if t.text == "CallLater" and _is_call(tokens, i)})
        if cl:
            findings.append(_mk(R_CALLLATER_FRAME, parsed, method, cl[0], len(cl), False))

    # ---- Effects -----------------------------------------------------------
    eff_loop: list[int] = []
    eff_frame: Optional[int] = None
    for i, t in enumerate(tokens):
        if t.text in EFFECT_PLAY and _is_call(tokens, i):
            if _in_any_loop(method, t.line):
                eff_loop.append(t.line)
            elif frame:
                eff_frame = eff_frame or t.line
        elif t.text == "SEffectManager":
            if _in_any_loop(method, t.line):
                eff_loop.append(t.line)
            elif frame:
                eff_frame = eff_frame or t.line
    if eff_loop:
        findings.append(_mk(R_EFFECT_LOOP, parsed, method, eff_loop[0], len(eff_loop), True))
    if eff_frame is not None:
        findings.append(_mk(R_EFFECT_FRAME, parsed, method, eff_frame, 1, False))

    # ---- Sound -------------------------------------------------------------
    snd = sorted({tokens[i].line for i, t in enumerate(tokens)
                  if (t.text in {"PlaySound", "PlaySoundSet", "SoundPlay"} and _is_call(tokens, i))
                  and _in_any_loop(method, t.line)})
    if snd:
        findings.append(_mk(R_SOUND_LOOP, parsed, method, snd[0], len(snd), True))

    # ---- Inventory ---------------------------------------------------------
    inv_loop: list[int] = []
    inv_frame: Optional[int] = None
    for i, t in enumerate(tokens):
        if t.text in INVENTORY_ENUM and _is_call(tokens, i):
            if _in_any_loop(method, t.line):
                inv_loop.append(t.line)
            elif frame:
                inv_frame = inv_frame or t.line
    if inv_loop:
        findings.append(_mk(R_INVENTORY_LOOP, parsed, method, inv_loop[0], len(inv_loop), True))
    if inv_frame is not None:
        findings.append(_mk(R_INVENTORY_FRAME, parsed, method, inv_frame, 1, False))

    # ---- foreach over item collections in frame path -----------------------
    if frame:
        for i in range(len(tokens) - 6):
            if tokens[i].text != "foreach":
                continue
            window = tokens[i : i + 40]
            if any(t.text in {"GetItems", "GetObjects", "GetCargoItems"} for t in window):
                findings.append(_mk(R_FOREACH_ITEMS_FRAME, parsed, method, tokens[i].line, 1, False))
                break

    # ---- Terrain queries ---------------------------------------------------
    terr = sorted({tokens[i].line for i, t in enumerate(tokens)
                   if t.text in TERRAIN_FUNCS and _is_call(tokens, i)
                   and _in_any_loop(method, t.line)})
    if terr:
        findings.append(_mk(R_TERRAIN_LOOP, parsed, method, terr[0], len(terr), True))

    # ---- Repeated singleton access ----------------------------------------
    gg_count = len(_ident_calls(tokens, "GetGame"))
    if gg_count >= 4:
        gg_line = tokens[gg[0]].line if gg else method.line
        findings.append(_mk(R_GETGAME_REPEAT, parsed, method, gg_line, gg_count, False))
    gp_count = len(player_hits)
    if gp_count >= 3:
        findings.append(_mk(R_GETPLAYER_REPEAT, parsed, method, player_hits[0], gp_count, False))
    dg_count = len(_ident_calls(tokens, "GetDayZGame")) + sum(1 for t in tokens if t.text == "g_Game")
    if dg_count >= 4:
        line = next((t.line for t in tokens if t.text in {"GetDayZGame", "g_Game"}), method.line)
        findings.append(_mk(R_DAYZGAME_REPEAT, parsed, method, line, dg_count, False))

    # ---- Repeated config getters (not in loop) -----------------------------
    if len(cfg_hits) >= 3 and not cfg_loop:
        findings.append(_mk(R_CONFIG_REPEAT, parsed, method, cfg_hits[0], len(cfg_hits), False))

    # ---- Per-frame override marker ----------------------------------------
    if frame and not findings:
        findings.append(_mk(R_UPDATE_OVERRIDE, parsed, method, method.line, 1, False))

    return findings


# ---------------------------------------------------------------------------
# Per-class detection
# ---------------------------------------------------------------------------

def _static_containers(parsed: ParsedFile, cls: ClassInfo) -> list[str]:
    tokens = parsed.tokens
    depth = 0
    names: list[str] = []
    pending: list[Token] = []
    for idx in range(cls.block.start_token, cls.block.end_token + 1):
        t = tokens[idx]
        if t.text == "{":
            depth += 1
            continue
        if t.text == "}":
            depth -= 1
            continue
        if depth != 1:
            continue
        if t.text == ";":
            texts = [p.text for p in pending]
            if "static" in texts:
                for j, name in enumerate(texts):
                    if name in ("array", "map", "set") and j + 1 < len(texts):
                        # field name is the last identifier before ';' or '='
                        ident_after: Optional[str] = None
                        for k in range(j + 1, len(texts)):
                            if texts[k] == "=":
                                break
                            if texts[k] in ("<", ">", ",", "ref", "autoptr"):
                                continue
                            if _is_identifier(texts[k]):
                                ident_after = texts[k]
                        if ident_after:
                            names.append(ident_after)
            pending = []
        else:
            pending.append(t)
    return names


def _is_identifier(text: str) -> bool:
    return bool(text) and (text[0].isalpha() or text[0] == "_")


def detect_class(parsed: ParsedFile, cls: ClassInfo) -> list[Finding]:
    findings: list[Finding] = []
    fields = _static_containers(parsed, cls)
    if not fields:
        return findings

    all_tokens = parsed.tokens[cls.block.start_token : cls.block.end_token + 1]
    writes = 0
    write_line = cls.line
    for name in fields:
        for i, t in enumerate(all_tokens):
            if t.text == name and i + 1 < len(all_tokens) and all_tokens[i + 1].text == ".":
                if i + 2 < len(all_tokens) and all_tokens[i + 2].text in {"Insert", "Set", "Add", "InsertAt"}:
                    writes += 1
                    write_line = write_line if writes > 1 else t.line
    if writes == 0:
        return findings

    has_eviction = any(
        t.text in {"Remove", "RemoveAt", "Clear", "Erase", "Delete"} and _is_call(all_tokens, i)
        for i, t in enumerate(all_tokens)
    )
    # A repeating CallLater without Remove in the class is a separate rule.
    has_remove_call = any(
        t.text == "Remove" and _is_call(all_tokens, i) for i, t in enumerate(all_tokens)
    )
    has_clear = any(t.text == "Clear" and _is_call(all_tokens, i) for i, t in enumerate(all_tokens))

    if not has_eviction:
        method = next((m for m in cls.methods), None)
        if method is not None:
            findings.append(_mk(
                R_UNBOUNDED_CACHE, parsed, method, write_line, writes, False,
                description=(
                    f"Static container(s) {', '.join(fields)} are written but the class "
                    "never removes or clears entries."
                ),
                suggestion=(
                    "Bound the cache (size/age) or clear it when the mission/world changes. "
                    "Expose reset via FluxMemory and log size in diagnostics."
                ),
            ))

    repeat_timer = False
    timer_line = cls.line
    for i, t in enumerate(all_tokens):
        if t.text == "CallLater" and _is_call(all_tokens, i):
            # Look at the third argument for `true` (repeat flag).
            depth = 0
            args: list[str] = []
            current = ""
            for j in range(i + 1, min(i + 80, len(all_tokens))):
                tx = all_tokens[j].text
                if tx == "(":
                    depth += 1
                    continue
                if tx == ")":
                    depth -= 1
                    if depth == 0:
                        break
                    continue
                if depth == 1:
                    if tx == ",":
                        args.append(current)
                        current = ""
                    else:
                        current += tx
            args.append(current)
            joined = "|".join(args)
            if "|true" in joined.replace(" ", ""):
                repeat_timer = True
                timer_line = t.line
                break
    if repeat_timer and not (has_remove_call or has_clear):
        method = next((m for m in cls.methods), None)
        if method is not None:
            findings.append(_mk(
                R_CALLLATER_LEAK, parsed, method, timer_line, 1, False,
                description="A repeating CallLater is scheduled but the class never removes it.",
                suggestion="Store the method reference and Remove() it in teardown; guard against double scheduling.",
            ))

    return findings
