import math
from pathlib import Path

from flux_profiler.frames import compute_metrics, load_frametimes_csv, percentile


def test_percentile_linear_interpolation():
    vals = [1.0, 2.0, 3.0, 4.0]
    assert percentile(vals, 50) == 2.5
    assert percentile(vals, 0) == 1.0
    assert percentile(vals, 100) == 4.0


def test_metrics_are_internally_consistent():
    frametimes = [10.0] * 100
    m = compute_metrics(frametimes)
    assert m.frames == 100
    assert abs(m.avg_fps - 100.0) < 0.01
    assert abs(m.p1_low_fps - 100.0) < 0.01
    assert m.stutter_33 == 0


def test_one_percent_low_uses_slowest_frames():
    normal = [5.0] * 990
    spikes = [50.0] * 10
    m = compute_metrics(normal + spikes)
    # slowest 1% = 10 frames at 50 ms -> 20 fps
    assert abs(m.p1_low_fps - 20.0) < 0.01
    assert m.stutter_33 == 10
    assert m.stutter_50 == 0  # strictly greater than 50.0


def test_warmup_discards_by_time_axis():
    ft = [100.0] * 20 + [10.0] * 80
    times = [i * 0.1 for i in range(20)] + [2.0 + i * 0.01 for i in range(80)]
    m = compute_metrics(ft, warmup_seconds=2.0, time_axis_s=times)
    assert m.frames == 80
    assert abs(m.avg_fps - 100.0) < 0.5


def test_presentmon_csv_detection(tmp_path: Path):
    p = tmp_path / "pm.csv"
    p.write_text("TimeInSeconds,MsBetweenPresents\n0.000,10.0\n0.010,10.0\n0.020,10.0\n",
                 encoding="utf-8")
    m, meta = load_frametimes_csv(p)
    assert meta["frametime_column"] == "MsBetweenPresents"
    assert m.frames == 3
    assert abs(m.avg_fps - 100.0) < 0.01


def test_generic_frametime_csv(tmp_path: Path):
    p = tmp_path / "g.csv"
    p.write_text("frametime_ms\n8.0\n8.0\n8.0\n", encoding="utf-8")
    m, meta = load_frametimes_csv(p)
    assert m.frames == 3
    assert abs(m.avg_fps - 125.0) < 0.01


def test_missing_frametime_column_raises(tmp_path: Path):
    p = tmp_path / "bad.csv"
    p.write_text("FrameID,GpuBusyMs\n1,2\n", encoding="utf-8")
    try:
        load_frametimes_csv(p)
    except ValueError as exc:
        assert "no frametime column" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_exhausted_warmup_and_invalid_frames(tmp_path):
    import pytest
    path = tmp_path / "short.csv"
    path.write_text("TimeInSeconds,MsBetweenPresents\n0,10\n1,nan\n2,11\n")
    assert load_frametimes_csv(path)[0].frames == 2
    with pytest.raises(ValueError, match="warmup"):
        load_frametimes_csv(path, 4)
    with pytest.raises(ValueError, match="warmup"):
        compute_metrics([10] * 100, 3)
