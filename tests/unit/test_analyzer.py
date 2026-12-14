from pathlib import Path

from flux_analyzer.analyzer import analyze_files, discover, score_findings, summarize


def test_ids_are_stable_and_unique(tmp_path: Path):
    src = """
    class A {
        void Update(float ts) {
            for (int i = 0; i < 3; i++) {
                GetGame().ConfigGetString("x");
            }
        }
    };
    """
    f = tmp_path / "A.c"
    f.write_text(src, encoding="utf-8")
    r1 = analyze_files(discover(tmp_path), tmp_path)
    r2 = analyze_files(discover(tmp_path), tmp_path)
    ids1 = sorted(x.id for x in r1.findings)
    ids2 = sorted(x.id for x in r2.findings)
    assert ids1 == ids2
    assert len(ids1) == len(set(ids1))


def test_scoring_is_sorted_and_banded(tmp_path: Path):
    src = """
    class A {
        void Update(float ts) {
            for (int i = 0; i < 3; i++) {
                GetGame().ConfigGetString("x");
                array<string> a = new array<string>();
            }
        }
        void Cold() { }
    };
    """
    (tmp_path / "A.c").write_text(src, encoding="utf-8")
    result = analyze_files(discover(tmp_path), tmp_path)
    rows = score_findings(result)
    assert rows
    assert rows == sorted(rows, key=lambda r: -r["score"])
    assert all(0.0 <= r["score"] <= 100.0 for r in rows)
    assert all(r["band"] in {"P0", "P1", "P2", "P3"} for r in rows)
    summary = summarize(rows, result)
    assert summary["total_findings"] == len(rows)
    assert summary["stats"]["files"] == 1


def test_side_inference():
    from flux_analyzer.analyzer import _infer_side
    assert _infer_side("5_mission/mission/missiongameplay.c", "5_mission") == "client"
    assert _infer_side("5_mission/mission/missionserver.c", "5_mission") == "server"
    assert _infer_side("4_world/entities/itembase.c", "4_world") == "shared"


def test_no_docs_does_not_replace_engine_map(tmp_path, monkeypatch):
    from flux_analyzer import cli
    monkeypatch.setattr(cli, "_repo_root", lambda: tmp_path)
    (tmp_path / "fixture.c").write_text("class Sample { void Tick() {} };")
    assert cli.run(cli.build_parser().parse_args(["--root", str(tmp_path), "--no-docs"])) == 0
    assert not (tmp_path / "research").exists()
