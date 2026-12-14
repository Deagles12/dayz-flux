"""`flux` — unified command dispatcher for DayZ Flux.

Design rules:
- Machine-readable output with `--json` on every read command.
- Stable exit codes: 0 ok, 1 gate failed, 2 usage/environment error, 3 not found.
- Never claims runtime success. `validate` = script compile gate only.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional

REPO = Path(__file__).resolve().parents[3]
TOOLS = REPO / "tools"
ANALYZER_DIR = TOOLS / "analyzer"
PROFILER_DIR = TOOLS / "profiler"
BENCH_DIR = TOOLS / "benchmark"
for p in (ANALYZER_DIR, PROFILER_DIR, BENCH_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

FINDINGS = REPO / "reports" / "analysis" / "findings.json"
SUMMARY = REPO / "reports" / "analysis" / "summary.json"
EXPERIMENTS = REPO / "experiments"
SCENARIOS = REPO / "benchmarks" / "scenarios"
BASELINES = REPO / "benchmarks" / "baselines"
RESULTS = REPO / "benchmarks" / "results"

DEFAULT_GAME = Path(r"F:\Steam\steamapps\common\DayZ")
DEFAULT_TOOLS = Path(r"F:\Steam\steamapps\common\DayZ Tools")
DEFAULT_VANILLA = Path(r"P:\scripts")
DEFAULT_VALIDATOR = Path(r"E:\codex\dayz-development\.venv\Scripts\dayz-script-validator.exe")
VANILLA_INDEX = Path(r"E:\codex\dayz-development\vanilla-index-1.30.164289.json")

EXIT_OK, EXIT_GATE, EXIT_ENV, EXIT_NOTFOUND = 0, 1, 2, 3


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _out(payload, as_json: bool, text: str = "") -> None:
    if as_json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    elif text:
        print(text)


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _validator() -> Optional[Path]:
    env = os.environ.get("DAYZ_SCRIPT_VALIDATOR")
    if env and Path(env).is_file():
        return Path(env)
    if DEFAULT_VALIDATOR.is_file():
        return DEFAULT_VALIDATOR
    found = shutil.which("dayz-script-validator")
    return Path(found) if found else None


def _vanilla_root() -> Path:
    env = os.environ.get("DAYZ_VANILLA_ROOT")
    if env and Path(env).is_dir():
        return Path(env)
    # Prefer the installed-build extraction when available. P:\scripts is a
    # WorkDrive snapshot and may be older than the game selected by --game-root.
    exact = REPO / "build" / "vanilla-1.30.164423" / "scripts"
    if exact.is_dir():
        return exact
    return DEFAULT_VANILLA


def _addons() -> list[Path]:
    src = REPO / "src"
    if not src.is_dir():
        return []
    return sorted(p for p in src.iterdir() if p.is_dir() and (p / "config.cpp").is_file())


def _load_findings() -> list[dict]:
    if not FINDINGS.is_file():
        raise FileNotFoundError(
            f"{FINDINGS} not found. Run: flux analyze --root P:\\scripts"
        )
    return _read_json(FINDINGS)


def _mount_p_drive() -> tuple[bool, str]:
    target = Path(r"E:\codex\dayz-development\project-drive")
    if DEFAULT_VANILLA.is_dir():
        return True, "P: already mounted"
    if not target.is_dir():
        return False, f"project drive missing: {target}"
    try:
        subprocess.run(["subst", "P:", str(target)], check=True, capture_output=True)
        return DEFAULT_VANILLA.is_dir(), "mounted P: via subst"
    except Exception as exc:
        return False, f"subst failed: {exc}"


# ---------------------------------------------------------------------------
# doctor
# ---------------------------------------------------------------------------

def cmd_doctor(args) -> int:
    checks = {}
    checks["python"] = {"ok": sys.version_info >= (3, 10), "value": sys.version.split()[0]}
    checks["git"] = {"ok": shutil.which("git") is not None, "value": shutil.which("git")}

    p_ok, p_msg = _mount_p_drive() if args.mount else (DEFAULT_VANILLA.is_dir(), "checked")
    checks["project_drive"] = {"ok": p_ok, "value": p_msg if p_ok else str(DEFAULT_VANILLA)}

    vanilla = _vanilla_root()
    script_count = 0
    if vanilla.is_dir():
        script_count = sum(1 for _ in vanilla.rglob("*.c"))
    checks["vanilla_scripts"] = {
        "ok": vanilla.is_dir() and script_count > 1000,
        "value": f"{vanilla} ({script_count:,} .c files)",
    }
    checks["dayz_client"] = {"ok": DEFAULT_GAME.is_dir(), "value": str(DEFAULT_GAME)}
    checks["dayz_tools"] = {"ok": DEFAULT_TOOLS.is_dir(), "value": str(DEFAULT_TOOLS)}
    checks["addon_builder"] = {
        "ok": (DEFAULT_TOOLS / "Bin" / "AddonBuilder" / "AddonBuilder.exe").is_file(),
        "value": str(DEFAULT_TOOLS / "Bin" / "AddonBuilder" / "AddonBuilder.exe"),
    }

    validator = _validator()
    checks["script_validator"] = {"ok": validator is not None, "value": str(validator or "not found")}
    checks["vanilla_index"] = {"ok": VANILLA_INDEX.is_file(), "value": str(VANILLA_INDEX)}
    checks["presentmon"] = {
        "ok": shutil.which("PresentMon") is not None or bool(os.environ.get("PRESENTMON_PATH")),
        "value": shutil.which("PresentMon") or os.environ.get("PRESENTMON_PATH") or "not found",
    }
    checks["nvidia_smi"] = {"ok": shutil.which("nvidia-smi") is not None,
                            "value": shutil.which("nvidia-smi") or "not found"}
    checks["analysis_outputs"] = {"ok": FINDINGS.is_file(), "value": str(FINDINGS)}
    checks["addons"] = {"ok": bool(_addons()), "value": [a.name for a in _addons()]}

    required = ["python", "git", "project_drive", "vanilla_scripts", "script_validator"]
    hard_ok = all(checks[k]["ok"] for k in required)
    payload = {
        "ok": hard_ok,
        "checks": checks,
        "exit_code": EXIT_OK if hard_ok else EXIT_GATE,
        "note": "PresentMon, GPU probe and AddonBuilder are optional for analysis, required for capture/build.",
    }
    if args.json:
        _out(payload, True)
    else:
        for name, c in checks.items():
            mark = "OK  " if c["ok"] else "MISS"
            value = c["value"]
            if isinstance(value, list):
                value = ", ".join(value)
            print(f"[{mark}] {name:<18} {value}")
        print()
        print("environment is usable for analysis" if hard_ok else "environment incomplete for analysis")
    return EXIT_OK if hard_ok else EXIT_GATE


# ---------------------------------------------------------------------------
# analyze / research
# ---------------------------------------------------------------------------

def cmd_analyze(args) -> int:
    sys.path.insert(0, str(ANALYZER_DIR))
    from flux_analyzer.cli import main as analyzer_main
    argv = ["--root", str(args.root or _vanilla_root()), "--out", str(args.out or REPO / "reports" / "analysis")]
    for t in args.target or []:
        argv += ["--target", t]
    if args.quiet:
        argv.append("--quiet")
    if args.json:
        argv.append("--json")
    if args.top:
        argv += ["--top", str(args.top)]
    return analyzer_main(argv)


def cmd_research(args) -> int:
    em = REPO / "research" / "engine-map" / "vanilla-engine-map.md"
    payload = {
        "engine_map": str(em) if em.is_file() else None,
        "engine_knowledge": str(REPO / "docs" / "ENGINE_KNOWLEDGE.md"),
        "api_capabilities": str(REPO / "docs" / "API_CAPABILITIES.md"),
        "external_projects": str(REPO / "research" / "external-projects" / "README.md"),
        "vanilla_root": str(_vanilla_root()),
        "vanilla_index": str(VANILLA_INDEX) if VANILLA_INDEX.is_file() else None,
    }
    if args.json:
        _out(payload, True)
    else:
        for k, v in payload.items():
            print(f"{k:<20} {v}")
    return EXIT_OK


# ---------------------------------------------------------------------------
# candidates
# ---------------------------------------------------------------------------

def _filter_rows(rows, args) -> list[dict]:
    if getattr(args, "band", None):
        rows = [r for r in rows if r["band"] in args.band]
    if getattr(args, "category", None):
        rows = [r for r in rows if r["category"] in args.category]
    if getattr(args, "module", None):
        rows = [r for r in rows if r["module"] in args.module]
    if getattr(args, "rule", None):
        rows = [r for r in rows if r["rule_id"] in args.rule]
    return rows


def cmd_candidates(args) -> int:
    try:
        rows = _load_findings()
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_NOTFOUND
    rows = _filter_rows(rows, args)
    rows.sort(key=lambda r: -r["score"])

    if args.action == "show":
        hit = next((r for r in rows if r["id"].lower() == args.id.lower()), None)
        if hit is None:
            print(f"error: candidate {args.id} not found", file=sys.stderr)
            return EXIT_NOTFOUND
        print(json.dumps(hit, indent=2, ensure_ascii=False))
        return EXIT_OK

    limit = args.limit or 25
    top = rows[:limit]
    if args.json:
        _out({"total": len(rows), "shown": len(top), "candidates": top}, True)
        return EXIT_OK
    print(f"{'ID':<18} {'Score':>6} {'Band':<4} {'Rule':<10} Location")
    for r in top:
        owner = f"{r['class']}::{r['method']}" if r["class"] else r["method"]
        print(f"{r['id']:<18} {r['score']:6.1f} {r['band']:<4} {r['rule_id']:<10} "
              f"{r['file']}:{r['line']}  {owner}")
    print(f"\n{len(rows):,} candidates match; showing {len(top)}. "
          f"`flux candidates show <ID>` for detail.")
    return EXIT_OK


# ---------------------------------------------------------------------------
# experiments
# ---------------------------------------------------------------------------

def _experiment_path(exp_id: str) -> Path:
    return EXPERIMENTS / f"{exp_id}.json"


def cmd_experiment(args) -> int:
    EXPERIMENTS.mkdir(parents=True, exist_ok=True)

    if args.action == "create":
        rows = _load_findings()
        cand = next((r for r in rows if r["id"].lower() == args.id.lower()), None)
        if cand is None:
            print(f"error: candidate {args.id} not found", file=sys.stderr)
            return EXIT_NOTFOUND
        path = _experiment_path(cand["id"])
        if path.exists() and not args.force:
            print(f"exists: {path} (use --force)", file=sys.stderr)
            return EXIT_GATE
        payload = {
            "schema": "flux.experiment/1",
            "id": cand["id"],
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "status": "RESEARCHING",
            "candidate": cand,
            "hypothesis": "State the measurable bottleneck and the expected direction.",
            "patch": {"module": "", "files": [], "summary": ""},
            "measurements": {"baseline": [], "treatment": []},
            "evidence": {"compile": None, "validator": None, "benchmark": None},
            "risks": [],
            "compatibility": [],
            "notes": "",
        }
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"created {path}")
        return EXIT_OK

    if args.action == "status":
        if args.id:
            path = _experiment_path(args.id)
            if not path.is_file():
                print(f"error: {path} not found", file=sys.stderr)
                return EXIT_NOTFOUND
            print(json.dumps(_read_json(path), indent=2, ensure_ascii=False))
            return EXIT_OK
        statuses = {}
        for p in sorted(EXPERIMENTS.glob("*.json")):
            try:
                statuses[p.stem] = _read_json(p).get("status", "UNKNOWN")
            except Exception:
                statuses[p.stem] = "INVALID_JSON"
        if args.json:
            _out(statuses, True)
        else:
            for k, v in statuses.items():
                print(f"{k:<20} {v}")
        return EXIT_OK

    if args.action == "run":
        path = _experiment_path(args.id)
        if not path.is_file():
            print(f"error: {path} not found", file=sys.stderr)
            return EXIT_NOTFOUND
        exp = _read_json(path)
        module = exp.get("patch", {}).get("module")
        if not module:
            print("error: experiment has no patch.module; set it before running", file=sys.stderr)
            return EXIT_ENV
        addon = REPO / "src" / module
        if not addon.is_dir():
            print(f"error: module not found: {addon}", file=sys.stderr)
            return EXIT_NOTFOUND
        rc = _validate_addon(addon, args)
        exp["evidence"]["validator"] = {"passed": rc == 0, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        exp["status"] = "COMPILED" if rc == 0 else "BLOCKED"
        path.write_text(json.dumps(exp, indent=2, encoding="utf-8"), encoding="utf-8")
        print(f"validator {'PASS' if rc == 0 else 'FAIL'}; experiment status -> {exp['status']}")
        print("runtime status remains NOT_RUN until a benchmark is recorded.")
        return rc

    if args.action == "compare":
        return cmd_benchmark(argparse.Namespace(
            action="compare", a=args.a, b=args.b, label_a=args.label_a,
            label_b=args.label_b, warmup=args.warmup, out=args.out,
            scenario=args.scenario, json=args.json,
        ))

    return EXIT_ENV


# ---------------------------------------------------------------------------
# validate / build
# ---------------------------------------------------------------------------

def _validate_addon(addon: Path, args) -> int:
    validator = _validator()
    if validator is None:
        print("error: dayz-script-validator not found (set DAYZ_SCRIPT_VALIDATOR)", file=sys.stderr)
        return EXIT_ENV
    vanilla = _vanilla_root()
    cmd = [str(validator), str(addon), "--terse"]
    if vanilla.is_dir():
        cmd += ["--vanilla-root", str(vanilla)]
    # Other Flux addons provide base classes (e.g. Flux_Core) and are legitimate
    # external consumers. Declaring them avoids false ES-UNDEFINED-CLASS-REF.
    for other in _addons():
        if other.resolve() != addon.resolve():
            cmd += ["--external-scripts", str(other)]
    if getattr(args, "game_root", None):
        cmd += ["--game-root", str(args.game_root)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    output = (proc.stdout or "") + (proc.stderr or "")
    first = output.strip().splitlines()[0] if output.strip() else "NO OUTPUT"
    ok = proc.returncode == 0 and first.startswith("PASS")
    print(f"[{'PASS' if ok else 'FAIL'}] {addon.name}  ({first})")
    if not ok:
        for line in output.strip().splitlines()[1:20]:
            print(f"    {line}")
    return EXIT_OK if ok else EXIT_GATE


def cmd_validate(args) -> int:
    addons = _addons()
    if not addons:
        print("error: no addons under src/ (need config.cpp)", file=sys.stderr)
        return EXIT_ENV
    results = []
    worst = EXIT_OK
    for addon in addons:
        rc = _validate_addon(addon, args)
        results.append({"addon": addon.name, "passed": rc == 0})
        worst = max(worst, rc)
    if args.json:
        _out({"addons": results, "ok": worst == 0}, True)
    return worst


def cmd_build(args) -> int:
    addons = _addons()
    if not addons:
        print("error: no addons under src/", file=sys.stderr)
        return EXIT_ENV
    builder = DEFAULT_TOOLS / "Bin" / "AddonBuilder" / "AddonBuilder.exe"
    plan = []
    for addon in addons:
        plan.append({
            "addon": addon.name,
            "source": str(addon),
            "output": str(REPO / "build" / addon.name),
            "command": [str(builder), str(addon), str(REPO / "build" / addon.name),
                        "-prefix", addon.name, "-clear", "-packonly"],
        })
    if not args.pack:
        print("build plan (dry run; add --pack to execute if AddonBuilder is present):")
        for p in plan:
            print(f"  {p['addon']}: {p['source']} -> {p['output']}")
        print("\nNote: PBO packing is not required for script-only iteration in DayZDiag "
              "when using -filePatching. See docs/COMPATIBILITY.md.")
        return EXIT_OK

    if not builder.is_file():
        print(f"error: AddonBuilder not found at {builder}", file=sys.stderr)
        return EXIT_ENV
    (REPO / "build").mkdir(parents=True, exist_ok=True)
    worst = EXIT_OK
    for p in plan:
        Path(p["output"]).mkdir(parents=True, exist_ok=True)
        proc = subprocess.run(p["command"], capture_output=True, text=True)
        ok = proc.returncode == 0
        print(f"[{'OK' if ok else 'FAIL'}] {p['addon']}")
        if not ok:
            print((proc.stdout or "")[-1000:])
            worst = EXIT_GATE
    return worst


# ---------------------------------------------------------------------------
# compatibility
# ---------------------------------------------------------------------------

def cmd_compatibility(args) -> int:
    root = Path(args.root)
    if not root.is_dir():
        print(f"error: {root} is not a directory", file=sys.stderr)
        return EXIT_ENV

    import re
    modded: dict[str, list[str]] = {}
    pattern = re.compile(r"^\s*(?:modded\s+)?class\s+([A-Za-z_]\w*)", re.MULTILINE)
    for p in root.rglob("*.c"):
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for m in pattern.finditer(text):
            line_start = text.rfind("\n", 0, m.start()) + 1
            line = text[line_start:text.find("\n", m.start())]
            if "modded" in line or re.search(r"\bmodded\b", text[max(0, m.start()-20):m.start()]):
                modded.setdefault(m.group(1), []).append(str(p.relative_to(root)))

    # Vanilla classes (if the index is available) to flag modded-of-unknown.
    vanilla_classes = set()
    if VANILLA_INDEX.is_file() and args.check_vanilla:
        idx = _read_json(VANILLA_INDEX)
        vanilla_classes = set(idx.get("base_members", {}).keys()) | set(idx.get("classes", {}).keys()) \
            if isinstance(idx, dict) else set()

    conflicts = []
    for cls, files in sorted(modded.items()):
        unique = sorted(set(files))
        entry = {"class": cls, "files": unique, "mod_count": len(unique)}
        if len(unique) > 1:
            entry["severity"] = "high"
            entry["reason"] = "multiple mods use modded class on the same base"
            conflicts.append(entry)
        elif args.check_vanilla and vanilla_classes and cls not in vanilla_classes:
            entry["severity"] = "medium"
            entry["reason"] = "modded class base not found in vanilla index"
            conflicts.append(entry)

    payload = {
        "root": str(root),
        "modded_classes": len(modded),
        "conflicts": conflicts,
        "note": "Static conflict scan only. Super-chain order and requiredAddons must be reviewed manually.",
    }
    if args.json:
        _out(payload, True)
    else:
        print(f"modded classes: {len(modded)}")
        if conflicts:
            for c in conflicts:
                print(f"[{c['severity']}] {c['class']}: {c['reason']} ({', '.join(c['files'])})")
        else:
            print("no static conflicts detected")
    return EXIT_OK


# ---------------------------------------------------------------------------
# benchmark
# ---------------------------------------------------------------------------

def cmd_benchmark(args) -> int:
    from flux_benchmark.__main__ import main as bench_main
    if args.action == "list":
        names = []
        for f in sorted(SCENARIOS.glob("*.json")):
            if f.name == "index.json":
                continue
            data = _read_json(f)
            names.append({"id": data.get("id", f.stem), "name": data.get("name", ""),
                          "focus": data.get("focus", [])})
        if args.json:
            _out(names, True)
        else:
            for n in names:
                print(f"{n['id']:<28} {n['name']}")
        return EXIT_OK

    if args.action == "baseline":
        from flux_profiler.frames import load_frametimes_csv
        rows = []
        for csv in args.csv or []:
            m, meta = load_frametimes_csv(csv, args.warmup)
            rows.append({"csv": str(csv), "metrics": m.to_dict(), "meta": meta})
        out = BASELINES / f"{args.scenario}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"scenario": args.scenario, "runs": rows}, indent=2), encoding="utf-8")
        print(f"baseline written: {out} ({len(rows)} run(s))")
        return EXIT_OK

    if args.action == "compare":
        argv = ["compare", "--a", *[str(x) for x in args.a], "--b", *[str(x) for x in args.b],
                "--label-a", args.label_a, "--label-b", args.label_b,
                "--warmup", str(args.warmup)]
        if args.scenario:
            argv += ["--scenario", args.scenario]
        if args.out:
            argv += ["--out", str(args.out)]
        if args.json:
            argv.append("--json")
        return bench_main(argv)

    if args.action == "schedule":
        from flux_benchmark.stats import abba_schedule
        for i, mode in enumerate(abba_schedule(args.runs), 1):
            print(f"{i:2d}  {mode}")
        return EXIT_OK

    if args.action == "report":
        latest = sorted(RESULTS.glob("**/comparison*.json"), key=lambda p: p.stat().st_mtime)
        if not latest:
            print("error: no comparison reports in benchmarks/results", file=sys.stderr)
            return EXIT_NOTFOUND
        print(latest[-1].read_text(encoding="utf-8"))
        return EXIT_OK

    return EXIT_ENV


# ---------------------------------------------------------------------------
# status / report
# ---------------------------------------------------------------------------

def _project_status() -> dict:
    summary = _read_json(SUMMARY) if SUMMARY.is_file() else {}
    exps = {}
    for p in sorted(EXPERIMENTS.glob("*.json")):
        try:
            exps[p.stem] = _read_json(p).get("status", "UNKNOWN")
        except Exception:
            exps[p.stem] = "INVALID"
    scenarios = len([f for f in SCENARIOS.glob("*.json") if f.name != "index.json"])
    return {
        "repo": str(REPO),
        "build": "1.30.164.423",
        "analysis": {
            "available": bool(summary),
            "generated_at": summary.get("generated_at"),
            "files": summary.get("stats", {}).get("files"),
            "findings": summary.get("total_findings"),
            "bands": summary.get("by_band", {}),
        },
        "addons": [a.name for a in _addons()],
        "experiments": exps,
        "scenarios": scenarios,
        "runtime_verified_modules": 0,
        "note": "No module has a recorded A/B benchmark yet; runtime claims are NOT_RUN.",
    }


def cmd_status(args) -> int:
    payload = _project_status()
    if args.json:
        _out(payload, True)
        return EXIT_OK
    a = payload["analysis"]
    print(f"DayZ Flux @ {payload['build']}")
    print(f"analysis : {'yes' if a['available'] else 'no'}"
          f"  files={a['files']}  findings={a['findings']}  bands={a['bands']}")
    print(f"addons   : {', '.join(payload['addons']) or '(none)'}")
    print(f"scenarios: {payload['scenarios']}")
    print(f"experiments: {payload['experiments'] or '(none)'}")
    print(f"runtime-verified modules: {payload['runtime_verified_modules']}")
    print(payload["note"])
    return EXIT_OK


def cmd_report(args) -> int:
    status = _project_status()
    lines = ["# DayZ Flux — Project Report", "",
             f"Generated: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}", "",
             "## Platform", "",
             f"- Target build: `{status['build']}`",
             f"- Analyzer findings: **{status['analysis'].get('findings')}**",
             f"- Addons: {', '.join(status['addons']) or 'none'}",
             f"- Scenarios defined: {status['scenarios']}",
             f"- Experiments: {len(status['experiments'])}",
             "",
             "## Verification status", "",
             "| Area | State |", "|---|---|",
             "| Static analysis | Verified run |",
             "| Script compile gate | See `flux validate` output |",
             "| Runtime FPS deltas | **NOT_RUN** |",
             "", "## Experiments", ""]
    if status["experiments"]:
        lines += [f"- `{k}`: {v}" for k, v in status["experiments"].items()]
    else:
        lines.append("_None yet._")
    lines += ["", "## Next", ""]
    if (REPO / "docs" / "NEXT_TASKS.md").is_file():
        lines.append((REPO / "docs" / "NEXT_TASKS.md").read_text(encoding="utf-8")[:4000])
    out = Path(args.out) if args.out else REPO / "reports" / "PROJECT_REPORT.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"report written: {out}")
    return EXIT_OK


# ---------------------------------------------------------------------------
# parser
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="flux", description="DayZ Flux platform CLI")
    sub = p.add_subparsers(dest="command", required=True)

    d = sub.add_parser("doctor", help="Check the local environment")
    d.add_argument("--mount", action="store_true", help="Mount P: if missing")
    d.add_argument("--json", action="store_true")
    d.set_defaults(func=cmd_doctor)

    r = sub.add_parser("research", help="Show research artifacts")
    r.add_argument("--json", action="store_true")
    r.set_defaults(func=cmd_research)

    a = sub.add_parser("analyze", help="Run the static analyzer")
    a.add_argument("--root", type=Path)
    a.add_argument("--out", type=Path)
    a.add_argument("--target", action="append", choices=["runtime", "memory", "inventory", "ui",
                                                          "effects", "audio", "architecture", "all"])
    a.add_argument("--top", type=int)
    a.add_argument("--quiet", action="store_true")
    a.add_argument("--json", action="store_true")
    a.set_defaults(func=cmd_analyze)

    c = sub.add_parser("candidates", help="Query the candidate registry")
    c.add_argument("action", nargs="?", default="list", choices=["list", "rank", "show"])
    c.add_argument("id", nargs="?")
    c.add_argument("--limit", type=int, default=25)
    c.add_argument("--band", action="append")
    c.add_argument("--category", action="append")
    c.add_argument("--module", action="append")
    c.add_argument("--rule", action="append")
    c.add_argument("--json", action="store_true")
    c.set_defaults(func=cmd_candidates)

    e = sub.add_parser("experiment", help="Manage experiment records")
    e.add_argument("action", choices=["create", "status", "run", "compare"])
    e.add_argument("id", nargs="?")
    e.add_argument("--force", action="store_true")
    e.add_argument("--json", action="store_true")
    e.add_argument("--a", nargs="+", type=Path)
    e.add_argument("--b", nargs="+", type=Path)
    e.add_argument("--label-a", default="A")
    e.add_argument("--label-b", default="B")
    e.add_argument("--warmup", type=float, default=5.0)
    e.add_argument("--scenario")
    e.add_argument("--out", type=Path)
    e.set_defaults(func=cmd_experiment)

    v = sub.add_parser("validate", help="Compile gate for every src addon")
    v.add_argument("--game-root", type=Path)
    v.add_argument("--json", action="store_true")
    v.set_defaults(func=cmd_validate)

    b = sub.add_parser("build", help="Plan or run PBO packing")
    b.add_argument("--pack", action="store_true")
    b.set_defaults(func=cmd_build)

    comp = sub.add_parser("compatibility", help="Static mod conflict scan")
    comp.add_argument("action", nargs="?", default="check", choices=["check"])
    comp.add_argument("--root", type=Path, default=Path(r"F:\Steam\steamapps\common\DayZ"))
    comp.add_argument("--check-vanilla", action="store_true")
    comp.add_argument("--json", action="store_true")
    comp.set_defaults(func=cmd_compatibility)

    bm = sub.add_parser("benchmark", help="Benchmark scenarios and comparisons")
    bm.add_argument("action", choices=["list", "baseline", "compare", "schedule", "report"])
    bm.add_argument("--scenario")
    bm.add_argument("--csv", nargs="+", type=Path)
    bm.add_argument("--a", nargs="+", type=Path)
    bm.add_argument("--b", nargs="+", type=Path)
    bm.add_argument("--label-a", default="A")
    bm.add_argument("--label-b", default="B")
    bm.add_argument("--warmup", type=float, default=5.0)
    bm.add_argument("--runs", type=int, default=2)
    bm.add_argument("--out", type=Path)
    bm.add_argument("--json", action="store_true")
    bm.set_defaults(func=cmd_benchmark)

    s = sub.add_parser("status", help="Project status")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_status)

    rep = sub.add_parser("report", help="Generate a project report")
    rep.add_argument("--out", type=Path)
    rep.set_defaults(func=cmd_report)

    t = sub.add_parser("test", help="Run the Python test suite")
    t.add_argument("--regression", action="store_true")
    t.add_argument("--performance", action="store_true")
    t.set_defaults(func=cmd_test)

    return p


def cmd_test(args) -> int:
    candidates = [
        os.environ.get("FLUX_PYTEST"),
        str(REPO / ".venv" / "Scripts" / "pytest.exe"),
        str((_validator().parent / "pytest.exe") if _validator() else ""),
        shutil.which("pytest"),
    ]
    pytest = next((c for c in candidates if c and Path(c).is_file()), None)
    cmd = [pytest] if pytest else [sys.executable, "-m", "pytest"]
    cmd += [str(REPO / "tests"), "-q"]
    if args.regression:
        cmd += ["-m", "regression"]
    if args.performance:
        cmd += ["-m", "performance"]
    proc = subprocess.run(cmd)
    return proc.returncode


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
