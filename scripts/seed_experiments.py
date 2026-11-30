"""Seed the first experiment records from the analyzer registry.

Run once after `flux analyze`. Idempotent: existing files are left untouched so
hand-written updates are never overwritten.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FINDINGS = ROOT / "reports" / "analysis" / "findings.json"
OUT = ROOT / "experiments"

SELECTED = [
    {
        "id": "FLX-R010-1bdc80",
        "status": "COMPILED",
        "module": "Flux_UI",
        "hypothesis": (
            "NotificationUI.Update resolves five child widgets per fading notification per frame. "
            "Caching them per notification root removes 5*N widget-tree searches per frame without "
            "changing fade math or delete ordering."
        ),
        "summary": (
            "modded NotificationUI overrides Update; children are resolved once and stored in a bounded "
            "map keyed by the notification root. Feature flag ui.notification_cache falls back to super."
        ),
        "integration": "Shipped in Flux_UI and enabled by default (flag can disable).",
        "risks": [
            "Update body is copied from vanilla; a future build change must be re-diffed.",
            "Stale widget references if the notification root is destroyed outside the alpha<=0 path.",
        ],
        "compat": ["Vanilla-only override of a client UI class; no server interaction."],
    },
    {
        "id": "FLX-R023-4be64a",
        "status": "RESEARCHING",
        "module": "Flux_Runtime",
        "hypothesis": (
            "MissionGameplay.OnUpdate calls UIManager.FindMenu for five menus every frame. Caching the "
            "menu references and invalidating on open/close would remove five registry walks per frame."
        ),
        "summary": (
            "Proposed: a FluxMenuBinder that stores menu pointers and is invalidated from the menu "
            "open/close events. Not implemented yet because replacing MissionGameplay.OnUpdate wholesale "
            "is too invasive; a narrower hook is required."
        ),
        "integration": "NOT_IMPLEMENTED — needs a verified menu lifecycle event before patching.",
        "risks": [
            "A stale menu pointer after close is a use-after-free class of bug.",
            "Replacing the full OnUpdate body would conflict with every mod that overrides it.",
        ],
        "compat": ["High conflict surface: many mods override MissionGameplay.OnUpdate."],
    },
    {
        "id": "FLX-R003-57ee24",
        "status": "RESEARCHING",
        "module": "Flux_Core",
        "hypothesis": (
            "ActionSkinning.SpawnItems performs repeated ConfigGet* lookups inside a loop. Resolving the "
            "config subtree once per action would cut config traversals N-fold."
        ),
        "summary": (
            "Proposed: route the reads through FluxConfigCache keyed by the action's config path, with "
            "invalidation on mission start. Not implemented because the function is event-driven (skinning), "
            "so the expected win is small and must be ranked against cleaner targets."
        ),
        "integration": "NOT_IMPLEMENTED — cache utility exists (FluxConfigCache); call site not patched.",
        "risks": ["Config values are assumed immutable during a mission; verify per path."],
        "compat": ["Low: local cache only, no signature change."],
    },
    {
        "id": "FLX-R021-d135e0",
        "status": "COMPILED",
        "module": "Flux_Inventory",
        "hypothesis": (
            "Environment.BodyPartHeatProperties enumerates inventory items inside a loop. Diffing a "
            "classname/count snapshot (FluxInventorySnapshot) avoids rebuilding UI state when nothing changed."
        ),
        "summary": (
            "FluxInventorySnapshot captures counts via EnumerateInventory(PREORDER) and exposes Differs/"
            "ChangedTypes for targeted updates. This is a library; wiring it into the heat UI is a separate "
            "reviewed change."
        ),
        "integration": "Library shipped. Vanilla call site NOT patched yet.",
        "risks": ["Snapshot ignores condition/quantity metadata; extend before using for UI text."],
        "compat": ["Additive API only."],
    },
    {
        "id": "FLX-R017-4b35b1",
        "status": "COMPILED",
        "module": "Flux_Effects",
        "hypothesis": (
            "DayZGame.OnUpdate creates client effects inside a per-frame path. A keyed cooldown gate can "
            "collapse duplicate requests from mods that poll instead of reacting to events."
        ),
        "summary": (
            "FluxEffectGate.Allow(key, cooldownMs) provides a bounded dedupe map. It does not alter "
            "SEffectManager; call sites opt in with a cadence matching their intent."
        ),
        "integration": "Library shipped. Vanilla call site NOT patched (changing effect cadence is a visual change).",
        "risks": ["A wrong cooldown could hide a tactically relevant effect; out of scope to change vanilla."],
        "compat": ["Additive API only; no vanilla override."],
    },
]

PROTOCOL = {
    "scenarios": ["04-chernogorsk", "08-full-inventory", "16-many-effects"],
    "warmup_seconds": 10,
    "capture_seconds": 120,
    "runs_per_arm": 5,
    "order": "ABBA",
    "arms": {"A": "vanilla", "B": "vanilla + this module only"},
    "statistics": "bootstrap 95% CI + Mann-Whitney U; verdict only if CI excludes zero",
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    findings = json.loads(FINDINGS.read_text(encoding="utf-8"))
    by_id = {f["id"]: f for f in findings}

    written = 0
    for spec in SELECTED:
        path = OUT / f"{spec['id']}.json"
        if path.exists():
            continue
        cand = by_id.get(spec["id"])
        if cand is None:
            raise SystemExit(f"candidate {spec['id']} not in findings.json; rerun flux analyze")
        payload = {
            "schema": "flux.experiment/1",
            "id": spec["id"],
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "status": spec["status"],
            "runtime_status": "NOT_RUN",
            "candidate": cand,
            "hypothesis": spec["hypothesis"],
            "patch": {
                "module": spec["module"],
                "summary": spec["summary"],
                "integration": spec["integration"],
                "files": [],
            },
            "measurement_protocol": PROTOCOL,
            "measurements": {"baseline": [], "treatment": []},
            "evidence": {
                "validator": {"passed": spec["status"] in ("COMPILED", "TESTED", "VERIFIED")},
                "benchmark": None,
                "note": "Validator PASS proves the script parses and resolves; it does not prove a speedup.",
            },
            "risks": spec["risks"],
            "compatibility": spec["compat"],
            "notes": "",
        }
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        written += 1

    print(f"wrote {written} experiment(s); {len(SELECTED) - written} already existed")


if __name__ == "__main__":
    main()
