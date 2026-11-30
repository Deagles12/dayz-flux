"""Build a traceable static audit inventory from exact-build analyzer output.

This tool does not claim to resolve virtual calls or runtime frequencies. It
records the method bodies and textual references that a reviewer can inspect.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SOURCE = REPO / "build" / "vanilla-1.30.164423" / "scripts"
FINDINGS = REPO / "reports" / "analysis" / "findings.json"
AUDIT = REPO / "reports" / "audit" / "p0-p1-audit.json"
WORKLIST = REPO / "reports" / "audit" / "p0-p1-worklist.json"


def method_body(text: str, owner: str, name: str) -> tuple[str, int, int] | None:
    fallback = None
    for match in re.finditer(r"\b" + re.escape(name) + r"\s*\(", text):
        depth = 1
        index = match.end()
        while index < len(text) and depth:
            depth += (text[index] == "(") - (text[index] == ")")
            index += 1
        while index < len(text):
            if text[index].isspace():
                index += 1
                continue
            if text.startswith("//", index):
                newline = text.find("\n", index)
                index = len(text) if newline < 0 else newline + 1
                continue
            if text.startswith("/*", index):
                end_comment = text.find("*/", index + 2)
                index = len(text) if end_comment < 0 else end_comment + 2
                continue
            break
        if depth or index >= len(text) or text[index] != "{":
            continue
        start = text.rfind("\n", 0, match.start()) + 1
        body_start = index
        depth = 1
        index += 1
        while index < len(text) and depth:
            depth += (text[index] == "{") - (text[index] == "}")
            index += 1
        if depth == 0:
            found = (text[start:index], text.count("\n", 0, start) + 1, text.count("\n", 0, index) + 1)
            if fallback is None:
                fallback = found
            classes = list(re.finditer(r"\bclass\s+(\w+)", text[: match.start()], re.I))
            if classes and classes[-1].group(1).lower() == owner.lower():
                return found
    return fallback


def context(finding: dict) -> str:
    path = finding["file"].lower()
    if finding.get("in_frame"):
        return "FRAME_CALLBACK_STATIC; only while owning UI/mission path is active"
    if any(token in path for token in ("scriptconsole", "pluginconfigviewer", "sceneeditor", "cameratools", "debug")):
        return "DEVELOPER_OR_DEBUG_UI; interactive/tool path, not normal gameplay per-frame work"
    if finding.get("cold_path"):
        return "ANALYZER_COLD_PATH; verify lifecycle before considering runtime optimization"
    return "EVENT_OR_LIFECYCLE_UNKNOWN; static location alone does not establish frequency"


def recommendation(finding: dict) -> str:
    rule = finding["rule_id"]
    if rule in {"FLX-R010", "FLX-R012", "FLX-R023", "FLX-R025"}:
        return "Profile the active UI path; consider per-instance reference reuse or state-change gating only if measured, preserving UI behavior."
    if rule in {"FLX-R003", "FLX-R024"}:
        return "Check whether lookup inputs are invariant at that call site; hoist/cache only if so, with exact invalidation and measured repeat cost."
    if rule in {"FLX-R002", "FLX-R016"}:
        return "Inspect caller and lifecycle; localize repeated access only if measurable and values cannot change mid-method."
    if rule in {"FLX-R004", "FLX-R006"}:
        return "Check allocation lifetime/loop count; avoid pooling unless allocation profile proves it and ownership is safe."
    return "Inspect the full call path and profile before proposing a code change; the static rule does not prove waste."


def main() -> None:
    findings = json.loads(FINDINGS.read_text(encoding="utf-8"))
    priority = [item for item in findings if item.get("band") in {"P0", "P1"}]
    texts = {
        path: path.read_text(encoding="utf-8", errors="replace")
        for path in SOURCE.rglob("*.c")
    }
    by_suffix = {path.relative_to(SOURCE).as_posix().lower(): path for path in texts}
    rows = []
    for finding in priority:
        relative = finding["file"].replace("\\", "/").lower()
        path = by_suffix.get(relative)
        if path is None:
            path = next((p for key, p in by_suffix.items() if key.endswith(relative)), None)
        body = method_body(texts[path], finding["class"], finding["method"]) if path else None
        references = []
        call_pattern = re.compile(r"\b" + re.escape(finding["method"]) + r"\s*\(")
        declaration = re.compile(r"\b(?:void|bool|int|float|string|vector|Widget|EntityAI)\s+" + re.escape(finding["method"]) + r"\s*\(")
        for source_path, text in texts.items():
            for number, line in enumerate(text.splitlines(), 1):
                if call_pattern.search(line) and not declaration.search(line):
                    references.append({"file": source_path.relative_to(SOURCE).as_posix(), "line": number, "text": line.strip()[:220]})
        body_text = body[0] if body else ""
        rows.append({
            "id": finding["id"], "band": finding["band"], "rule_id": finding["rule_id"],
            "class": finding["class"], "method": finding["method"],
            "source": path.relative_to(SOURCE).as_posix() if path else finding["file"],
            "reported_line": finding["line"], "source_method_body_found": bool(body),
            "method_body_sha256": hashlib.sha256(body_text.encode()).hexdigest() if body else None,
            "method_source_span": [body[1], body[2]] if body else None,
            "static_method_reference_count_excluding_simple_declarations": len(references),
            "static_references_sample": references[:15],
            "static_frequency_classification": context(finding),
            "analyzer_frame_tag": bool(finding.get("in_frame")), "runtime_frequency": "NOT_MEASURED",
            "side_assessment": "3_Game/4_World is shared unless guarded by call site; 5_Mission UI/gameplay classes are client-side by class/path. No dedicated-server trace was run.",
            "enforce_patchability": "NOT_PROVEN_FOR_THIS_METHOD; exact-source validation covers only the compiled addons.",
            "false_positive_assessment": "UNRESOLVED_PER_METHOD; a heuristic finding is not evidence of a bottleneck.",
            "frame_time_impact": "NOT_MEASURED", "recommendation": recommendation(finding),
            "risk_and_test": "Behavior/state/cache invalidation risk; test exact scenario with vanilla fallback A/B, logs, and a five-repeat regression run.",
            "audit_status": "STATIC_METHOD_AND_REFERENCE_SCAN_ONLY", "runtime_status": "NOT_RUN",
        })
    bands = {name: sum(item["band"] == name for item in priority) for name in ("P0", "P1")}
    status = "PARTIAL_STATIC_AUDIT_RUNTIME_AND_MANUAL_CALLER_SEMANTICS_INCOMPLETE"
    report = {
        "date": "2026-11-30", "target_build": "1.30.164.423", "source_root": str(SOURCE),
        "input_finding_count": len(priority), "bands": bands, "audit_status": status,
        "limitations": [
            "The historical 18 P0 / 54 P1 inventory used a different WorkDrive source/rule set; this exact-build set is 14 P0 / 43 P1.",
            "Textual references do not resolve virtual dispatch, event registration, external mods, or observed rates.",
            "Method body hashes/spans prove which body was located, not that all callers were manually behavior-tested.",
            "No EnProfiler or DayZ runtime was run; measured fields remain NOT_RUN.",
        ],
        "findings": rows,
    }
    worklist = {
        "generated_at": "2026-11-30", "target_build": "1.30.164.423", "analyzer_root": str(SOURCE),
        "total": len(priority), "bands": bands, "audit_status": status,
        "evidence_note": "Exact-build method bodies and static textual references were located; runtime frequency, dynamic caller semantics, measured frame time, and per-method false-positive verdict remain unresolved. See p0-p1-audit.json.",
        "findings": [
            {key: value for key, value in finding.items() if key in {
                "id", "band", "rule_id", "file", "line", "class", "method", "module", "side", "count", "in_loop", "in_frame", "confidence", "cold_path"
            }} | {"audit_status": "STATIC_METHOD_AND_REFERENCE_SCAN_ONLY", "runtime_status": "NOT_RUN", "audit_record": "reports/audit/p0-p1-audit.json"}
            for finding in priority
        ],
    }
    AUDIT.parent.mkdir(parents=True, exist_ok=True)
    AUDIT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    WORKLIST.write_text(json.dumps(worklist, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"findings={len(rows)} bodies={sum(row['source_method_body_found'] for row in rows)} missing={sum(not row['source_method_body_found'] for row in rows)}")


if __name__ == "__main__":
    main()
