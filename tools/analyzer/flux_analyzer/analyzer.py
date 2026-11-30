"""Flux Analyzer orchestration: walk a script tree, parse, detect, rank, export."""

from __future__ import annotations

import hashlib
import json
import math
import os
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Iterable, Optional

from . import lexer
from .parser import ParsedFile, parse
from .rules import Finding, RULES, detect_class, detect_method

SCRIPT_SUFFIXES = {".c", ".cpp", ".h"}

ANALYSIS_VERSION = "0.1.0"

# Symbols whose frequency is worth tracking for the API capability map.
TRACKED_SYMBOLS = {
    "GetGame", "GetPlayer", "GetDayZGame", "GetInventory", "GetItemInHands",
    "ConfigGet", "ConfigGetText", "ConfigGetInt", "ConfigGetFloat", "ConfigGetString",
    "FindAnyWidget", "CreateWidgets", "CreateWidget", "GetWidget", "SetText", "SetColor",
    "CallLater", "Call", "Remove", "GetObjectsAtPosition", "GetObjectsAtPosition3D",
    "RaycastRV", "SEffectManager", "PlayInWorld", "PlayOnObject", "PlaySound",
    "EnumerateInventory", "foreach", "new array", "new map", "new set",
}


@dataclass
class FileStats:
    files: int = 0
    bytes: int = 0
    lines: int = 0
    classes: int = 0
    methods: int = 0
    loops: int = 0
    parse_warnings: int = 0


@dataclass
class AnalysisResult:
    root: str
    generated_at: str
    duration_seconds: float
    stats: FileStats
    findings: list[Finding]
    classes: list[dict]
    symbol_counts: dict[str, int]
    errors: list[str] = field(default_factory=list)


def _read_source(path: Path) -> str:
    data = path.read_bytes()
    # DayZ scripts are UTF-8 with BOM or plain UTF-8; a few older files are
    # Windows-1252. Never fail the whole run over one file's encoding.
    for enc in ("utf-8-sig", "utf-8", "cp1252"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _infer_module(rel: str) -> str:
    head = rel.replace("\\", "/").split("/", 1)[0].lower()
    return head


def _infer_side(rel: str, module: str) -> str:
    low = rel.replace("\\", "/").lower()
    if "missiongameplay" in low:
        return "client"
    if "missionserver" in low:
        return "server"
    if "missionmainmenu" in low or "missionoffline" in low:
        return "client"
    if any(part in low for part in ("/gui/", "/hud/", "inventorynew", "actiontargetscursor",
                                    "hud", "menu")):
        return "client"
    if module in ("1_core", "2_gamelib", "3_game", "4_world"):
        return "shared"
    if module == "5_mission":
        return "unknown"
    return "unknown"


def discover(root: Path, excludes: Optional[list[str]] = None) -> list[tuple[Path, str]]:
    excludes = excludes or []
    out: list[tuple[Path, str]] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            d for d in dirnames if d.lower() not in {"__pycache__", ".git", "node_modules"}
        )
        for name in sorted(filenames):
            if Path(name).suffix.lower() not in SCRIPT_SUFFIXES:
                continue
            full = Path(dirpath) / name
            rel = str(full.relative_to(root)).replace("\\", "/")
            if any(ex in rel for ex in excludes):
                continue
            out.append((full, rel))
    return out


def analyze_files(files: Iterable[tuple[Path, str]], root: Path,
                  progress: Optional[callable] = None) -> AnalysisResult:
    started = time.perf_counter()
    stats = FileStats()
    findings: list[Finding] = []
    classes_out: list[dict] = []
    symbol_counts: dict[str, int] = {k: 0 for k in TRACKED_SYMBOLS}
    errors: list[str] = []

    files = list(files)
    total = len(files)

    for index, (path, rel) in enumerate(files, 1):
        try:
            source = _read_source(path)
        except OSError as exc:
            errors.append(f"{rel}: {exc}")
            continue

        lexed = lexer.lex(source)
        parsed = parse(
            path=str(path), rel_path=rel, source=source,
            tokens=lexed.tokens, directives=lexed.directives,
            line_count=lexed.line_count, warnings=lexed.warnings,
        )
        parsed.module = _infer_module(rel)
        parsed.side = _infer_side(rel, parsed.module)

        stats.files += 1
        stats.bytes += len(source.encode("utf-8", errors="ignore"))
        stats.lines += lexed.line_count
        stats.classes += len(parsed.classes)
        stats.methods += len(parsed.methods)
        stats.loops += sum(1 for _ in parsed.root.descendants("loop"))
        stats.parse_warnings += len(lexed.warnings)

        for sym in TRACKED_SYMBOLS:
            if sym == "new array":
                symbol_counts[sym] += sum(
                    1 for i in range(len(lexed.tokens) - 1)
                    if lexed.tokens[i].text == "new" and lexed.tokens[i + 1].text == "array"
                )
            elif sym == "new map":
                symbol_counts[sym] += sum(
                    1 for i in range(len(lexed.tokens) - 1)
                    if lexed.tokens[i].text == "new" and lexed.tokens[i + 1].text == "map"
                )
            elif sym == "new set":
                symbol_counts[sym] += sum(
                    1 for i in range(len(lexed.tokens) - 1)
                    if lexed.tokens[i].text == "new" and lexed.tokens[i + 1].text == "set"
                )
            else:
                symbol_counts[sym] += sum(1 for t in lexed.tokens if t.text == sym)

        for cls in parsed.classes:
            classes_out.append({
                "name": cls.name,
                "base": cls.base,
                "modded": cls.is_modded,
                "file": rel,
                "line": cls.line,
                "methods": len(cls.methods),
                "module": parsed.module,
                "side": parsed.side,
            })
            findings.extend(detect_class(parsed, cls))

        for method in parsed.methods:
            findings.extend(detect_method(parsed, method))

        if progress is not None and (index % 250 == 0 or index == total):
            progress(index, total)

    # Stable, collision-resistant identifiers.
    for f in findings:
        key = f"{f.rule_id}|{f.rel_path}|{f.line}|{f.class_name}|{f.method_name}"
        digest = hashlib.sha1(key.encode("utf-8")).hexdigest()[:6]
        f.id = f"FLX-{f.rule_id.split('-')[-1]}-{digest}"

    findings.sort(key=lambda f: (f.category, f.rule_id, f.rel_path, f.line))

    return AnalysisResult(
        root=str(root),
        generated_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        duration_seconds=round(time.perf_counter() - started, 2),
        stats=stats,
        findings=findings,
        classes=classes_out,
        symbol_counts=symbol_counts,
        errors=errors,
    )


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------

def _frequency_weight(f: Finding) -> float:
    if f.in_frame:
        return 3.0
    if f.in_loop:
        return 2.2
    return 1.0


def _cold_factor(f: Finding) -> float:
    return 0.4 if f.cold_path else 1.0


def score_findings(result: AnalysisResult) -> list[dict]:
    rows: list[dict] = []
    for f in result.findings:
        volume = 1.0 + math.log2(1.0 + max(0, f.count))
        raw = (f.impact * _frequency_weight(f) * volume * _cold_factor(f)) / (f.effort * f.risk)
        rows.append({"finding": f, "raw": raw})

    peak = max((r["raw"] for r in rows), default=1.0) or 1.0
    out: list[dict] = []
    for r in rows:
        f: Finding = r["finding"]
        norm = 100.0 * math.sqrt(r["raw"] / peak)
        score = round(norm, 1)
        if score >= 80:
            band = "P0"
        elif score >= 60:
            band = "P1"
        elif score >= 40:
            band = "P2"
        else:
            band = "P3"
        out.append({
            "id": f.id,
            "rule_id": f.rule_id,
            "rule": f.rule_name,
            "category": f.category,
            "severity": f.severity,
            "confidence": f.confidence,
            "module": f.module,
            "side": f.side,
            "file": f.rel_path,
            "line": f.line,
            "class": f.class_name,
            "method": f.method_name,
            "count": f.count,
            "in_loop": f.in_loop,
            "in_frame": f.in_frame,
            "cold_path": f.cold_path,
            "impact": f.impact,
            "effort": f.effort,
            "risk": f.risk,
            "score": score,
            "band": band,
            "description": f.description,
            "current_code": f.current_code,
            "suggestion": f.suggestion,
            "runtime_check": f.runtime_check,
            "evidence": f.evidence,
            "status": "DISCOVERED",
            "runtime_status": "NOT_RUN",
        })
    out.sort(key=lambda r: (-r["score"], r["rule_id"], r["file"], r["line"]))
    return out


def summarize(rows: list[dict], result: AnalysisResult) -> dict:
    by_rule: dict[str, dict] = {}
    by_category: dict[str, int] = {}
    by_module: dict[str, int] = {}
    by_band: dict[str, int] = {}
    for row in rows:
        r = by_rule.setdefault(row["rule_id"], {
            "rule_id": row["rule_id"], "rule": row["rule"], "category": row["category"],
            "severity": row["severity"], "occurrences": 0, "max_score": 0.0,
        })
        r["occurrences"] += 1
        r["max_score"] = max(r["max_score"], row["score"])
        by_category[row["category"]] = by_category.get(row["category"], 0) + 1
        by_module[row["module"]] = by_module.get(row["module"], 0) + 1
        by_band[row["band"]] = by_band.get(row["band"], 0) + 1

    return {
        "analysis_version": ANALYSIS_VERSION,
        "root": result.root,
        "generated_at": result.generated_at,
        "duration_seconds": result.duration_seconds,
        "stats": asdict(result.stats),
        "total_findings": len(rows),
        "by_band": by_band,
        "by_category": by_category,
        "by_module": by_module,
        "by_rule": sorted(by_rule.values(), key=lambda r: -r["occurrences"]),
        "symbol_counts": result.symbol_counts,
        "errors": result.errors[:50],
    }


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def write_csv(path: Path, rows: list[dict]) -> None:
    import csv

    path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "id", "rule_id", "rule", "category", "severity", "confidence", "module",
        "side", "file", "line", "class", "method", "count", "in_loop", "in_frame",
        "cold_path", "impact", "effort", "risk", "score", "band", "status", "runtime_status",
        "description", "current_code", "suggestion", "runtime_check", "evidence",
    ]
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
