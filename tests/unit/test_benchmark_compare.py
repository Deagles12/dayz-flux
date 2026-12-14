from pathlib import Path

from flux_benchmark.compare import compare_csvs, render_markdown


def write_arm(root: Path, name: str, frametime: float, runs: int, spike: float | None = None):
    d = root / name
    d.mkdir(parents=True, exist_ok=True)
    for r in range(runs):
        lines = ["TimeInSeconds,MsBetweenPresents"]
        t = 0.0
        for i in range(2000):
            ft = frametime
            if spike and i % 400 == 0:
                ft = spike
            t += ft / 1000.0
            lines.append(f"{t:.5f},{ft:.3f}")
        (d / f"run{r}.csv").write_text("\n".join(lines), encoding="utf-8")
    return d


def test_compare_detects_clear_improvement(tmp_path: Path):
    a = write_arm(tmp_path, "A", 8.0, 3, spike=40.0)
    b = write_arm(tmp_path, "B", 6.0, 3, spike=32.0)
    report = compare_csvs(sorted(a.glob("*.csv")), sorted(b.glob("*.csv")),
                          "Vanilla", "Flux", warmup=0.0)
    avg = next(m for m in report.metrics if m["metric"] == "avg_fps")
    assert avg["verdict"].startswith("IMPROVED")
    assert avg["delta_pct"] > 0
    md = render_markdown(report, "unit-test")
    assert "| P95 frametime (ms) |" in md
    assert "| Average FPS |" in md


def test_compare_single_run_is_honest(tmp_path: Path):
    a = write_arm(tmp_path, "A", 8.0, 1)
    b = write_arm(tmp_path, "B", 6.0, 1)
    report = compare_csvs(sorted(a.glob("*.csv")), sorted(b.glob("*.csv")))
    assert all(m["verdict"].startswith("INCONCLUSIVE") for m in report.metrics)
    assert report.warnings


def test_full_sessions_and_missing_memory(tmp_path):
    import json
    import pytest
    from flux_benchmark.frames_import import load_metrics

    def session(arm, mb):
        csv = next(write_arm(tmp_path, arm, 10, 1).glob("*.csv"))
        data = {"frametimes": load_metrics(csv, 5).metrics.to_dict(),
                "system": {"summary": {"proc_working_set_peak_mb": mb}}}
        path = csv.with_suffix(".json")
        path.write_text(json.dumps(data))
        return path

    a, b = session("a", 3200), session("b", 3300)
    rows = {r["metric"]: r for r in compare_csvs([a], [b]).metrics}
    assert rows["proc_working_set_peak_mb"]["delta_abs"] == 100
    assert rows["p95_frametime_ms"]["baseline_mean"] == 10
    report = compare_csvs([a], [session("c", None)])
    assert not any("working_set" in r["metric"] for r in report.metrics)
    assert any("RAM" in w for w in report.warnings)
    with pytest.raises(ValueError, match="warmup"):
        compare_csvs([a], [b], warmup=0)
    with pytest.raises(ValueError, match="duplicate"):
        compare_csvs([a], [a])


def test_abba_batch_requires_complete_cycles_and_matched_duration(tmp_path):
    import json
    import pytest
    from flux_benchmark.compare import compare_abba
    from flux_benchmark.frames_import import load_metrics

    csv = next(write_arm(tmp_path, "csv", 10, 1).glob("*.csv"))
    payload = {"frametimes": load_metrics(csv, 5).metrics.to_dict(),
               "system": {"summary": {"proc_working_set_peak_mb": 1234}}}
    for i, arm in enumerate("ABBA", 1):
        path = tmp_path / f"{i:02}-{arm}.json"
        path.write_text(json.dumps(payload))
    assert compare_abba(tmp_path, 1, 5).runs_a == 2
    with pytest.raises(ValueError, match="missing"):
        compare_abba(tmp_path, 2, 5)
    payload["frametimes"]["duration_s"] = 7
    path.write_text(json.dumps(payload))
    with pytest.raises(ValueError, match="duration"):
        compare_abba(tmp_path, 1, 5)
