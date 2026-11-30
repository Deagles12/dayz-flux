"""Generate the benchmark scenario profiles.

Run once: `python scripts/gen_scenarios.py`. Deterministic output.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "benchmarks" / "scenarios"

SCENARIOS = [
    dict(id="01-empty-field", name="Empty field", description="Open terrain, no nearby entities. Isolates terrain/vegetation and baseline overhead.", position=dict(x=7500, z=7500), world_hour=12, weather="clear", focus=["baseline", "cpu"], hotspots=["terrain", "sky"]),
    dict(id="02-dense-forest", name="Dense forest", description="High vegetation density near Berezino forest belt.", position=dict(x=12000, z=9000), world_hour=10, weather="clear", focus=["fps", "1%low"], hotspots=["vegetation", "shadows"]),
    dict(id="03-large-city", name="Large city", description="Elektrozavodsk urban core with many buildings and loot.", position=dict(x=10300, z=2400), world_hour=15, weather="clear", focus=["fps", "1%low", "stutter"], hotspots=["buildings", "inventory"]),
    dict(id="04-chernogorsk", name="Chernogorsk", description="Reference city route through the main square and hospital.", position=dict(x=6600, z=2600), world_hour=17, weather="clear", focus=["fps", "1%low"], hotspots=["buildings", "ui"]),
    dict(id="05-industrial", name="Industrial zone", description="Novodmitrovsk industrial with large sheds and vehicles.", position=dict(x=11500, z=9200), world_hour=13, weather="overcast", focus=["fps", "stutter"], hotspots=["buildings", "vehicles"]),
    dict(id="06-player-base", name="Large player base", description="Fully built base: walls, gates, crates, barrels, lights.", position=dict(x=8000, z=8000), world_hour=21, weather="clear", focus=["fps", "1%low", "memory"], hotspots=["basebuilding", "effects", "inventory"]),
    dict(id="07-many-items", name="Many items on ground", description="Hundreds of loose items in vicinity.", position=dict(x=8000, z=8000), world_hour=12, weather="clear", focus=["fps", "inventory"], hotspots=["inventory", "vicinity"]),
    dict(id="08-full-inventory", name="Overfull inventory", description="Player and two containers with hundreds of items open.", position=dict(x=8000, z=8000), world_hour=12, weather="clear", focus=["ui", "inventory"], hotspots=["inventory", "ui"]),
    dict(id="09-many-containers", name="Many containers", description="Nested cargo containers and attachments open simultaneously.", position=dict(x=8000, z=8000), world_hour=12, weather="clear", focus=["inventory", "ui"], hotspots=["containers", "ui"]),
    dict(id="10-vicinity", name="Many vicinity items", description="Dense loot around the player with vicinity panel open.", position=dict(x=8000, z=8000), world_hour=12, weather="clear", focus=["inventory"], hotspots=["vicinity"]),
    dict(id="11-rain", name="Heavy rain", description="Storm weather; tests weather effect and material updates.", position=dict(x=9000, z=7000), world_hour=14, weather="storm", focus=["fps", "effects"], hotspots=["weather", "effects"]),
    dict(id="12-night", name="Night", description="Night lighting with flashlights and base lights.", position=dict(x=8000, z=8000), world_hour=23, weather="clear", focus=["fps", "effects"], hotspots=["lighting", "effects"]),
    dict(id="13-vehicle-drive", name="Driving", description="Continuous vehicle route across mixed terrain.", position=dict(x=7000, z=7000), world_hour=12, weather="clear", focus=["fps", "stutter"], hotspots=["vehicles", "streaming"]),
    dict(id="14-zone-traversal", name="Zone traversal", description="Walk/teleport between forest, town and coast to exercise streaming.", position=dict(x=8000, z=8000), world_hour=12, weather="clear", focus=["stutter"], hotspots=["streaming", "lod"]),
    dict(id="15-long-session", name="Long session", description="30+ minutes idle-to-active to expose leaks and cache growth.", capture_seconds=1800, world_hour=12, weather="clear", focus=["memory", "leaks"], hotspots=["caches", "timers"]),
    dict(id="16-many-effects", name="Many client effects", description="Repeated smoke/fire/particles from a safe scripted source.", position=dict(x=8000, z=8000), world_hour=12, weather="clear", focus=["effects"], hotspots=["effects"]),
    dict(id="17-modded-server", name="Modded server", description="Representative mod set (D). Same route as scenario 04.", position=dict(x=6600, z=2600), world_hour=17, weather="clear", focus=["fps", "1%low", "compat"], hotspots=["mods", "inventory", "ui"], mods=["@CF", "@Expansion", "@DabsFramework"]),
]

DEFAULTS = dict(
    schema="flux.scenario/1",
    map="chernarusplus",
    camera=dict(yaw=0.0, pitch=-5.0),
    capture_seconds=120,
    warmup_seconds=10,
    min_runs=5,
    resolution="1920x1080",
    notes="Record exact graphics settings, mod list, and server build in the run manifest.",
)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for s in SCENARIOS:
        payload = {**DEFAULTS, **s}
        path = OUT / f"{s['id']}.json"
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    index = {s["id"]: s["name"] for s in SCENARIOS}
    (OUT / "index.json").write_text(json.dumps(index, indent=2), encoding="utf-8")
    print(f"wrote {len(SCENARIOS)} scenarios to {OUT}")


if __name__ == "__main__":
    main()
