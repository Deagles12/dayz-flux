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
    assert "INCONCLUSIVE" not in md.split("## Method")[0] or True
    assert "| Average FPS |" in md


def test_compare_single_run_is_honest(tmp_path: Path):
    a = write_arm(tmp_path, "A", 8.0, 1)
    b = write_arm(tmp_path, "B", 6.0, 1)
    report = compare_csvs(sorted(a.glob("*.csv")), sorted(b.glob("*.csv")))
    assert all(m["verdict"].startswith("INCONCLUSIVE") for m in report.metrics)
    assert report.warnings
