from types import SimpleNamespace

from flux_profiler import presentmon


def test_timed_capture_and_stale_file(monkeypatch, tmp_path):
    dest = tmp_path / "run.csv"
    calls = []

    def run(cmd, **kwargs):
        calls.append(cmd)
        dest.write_text("MsBetweenPresents\n12\n")
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr(presentmon.subprocess, "run", run)
    assert presentmon.capture("DayZ.exe", 60, dest, "pm").available
    assert calls[0][-3:] == ["--timed", "60", "--terminate_after_timed"]
    assert not presentmon.capture("DayZ.exe", 60, dest, "pm").available
    assert len(calls) == 1


def test_failed_capture_rejects_partial_file(monkeypatch, tmp_path):
    dest = tmp_path / "partial.csv"

    def run(cmd, **kwargs):
        dest.write_text("partial")
        return SimpleNamespace(returncode=1, stdout="", stderr="error")

    monkeypatch.setattr(presentmon.subprocess, "run", run)
    assert not presentmon.capture("DayZ.exe", 60, dest, "pm").available
