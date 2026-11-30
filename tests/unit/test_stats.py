from flux_benchmark.stats import (
    abba_schedule, bootstrap_ci, bootstrap_diff_ci, cliffs_delta, cohens_d,
    mann_whitney_u, compare_series,
)


def test_bootstrap_is_deterministic_with_seed():
    vals = [1.0, 2.0, 3.0, 4.0, 5.0]
    a = bootstrap_ci(vals, seed=7)
    b = bootstrap_ci(vals, seed=7)
    assert a == b


def test_bootstrap_diff_positive_for_higher_treatment():
    a = [10.0] * 20
    b = [20.0] * 20
    lo, hi = bootstrap_diff_ci(a, b, seed=1)
    assert lo > 0 and hi > 0


def test_mann_whitney_detects_separation():
    a = [1, 2, 3, 4, 5]
    b = [11, 12, 13, 14, 15]
    res = mann_whitney_u(a, b)
    assert res["p"] < 0.05


def test_mann_whitney_identical_samples():
    a = [5, 5, 5, 5]
    b = [5, 5, 5, 5]
    res = mann_whitney_u(a, b)
    assert res["p"] >= 0.99


def test_abba_order():
    seq = abba_schedule(2)
    assert seq == ["A", "B", "B", "A", "A", "B", "B", "A"]


def test_compare_series_marks_inconclusive_on_overlap():
    a = [100.0, 102.0, 98.0]
    b = [101.0, 99.0, 103.0]
    cmp = compare_series("avg_fps", a, b)
    assert cmp.verdict.startswith("INCONCLUSIVE")


def test_compare_series_marks_improved_on_clear_win():
    a = [100.0, 101.0, 99.0, 100.0]
    b = [150.0, 151.0, 149.0, 150.0]
    cmp = compare_series("avg_fps", a, b)
    assert cmp.verdict.startswith("IMPROVED")
    assert cmp.delta_pct > 0


def test_single_run_is_inconclusive():
    cmp = compare_series("avg_fps", [100.0], [150.0])
    assert cmp.verdict.startswith("INCONCLUSIVE")
    assert "2 runs" in cmp.verdict


def test_cliffs_delta_bounds():
    assert cliffs_delta([1, 2], [3, 4]) > 0.99
    assert cliffs_delta([3, 4], [1, 2]) < -0.99


def test_cohens_d_zero_when_no_variance_namespace():
    # Synthetic constant samples have zero pooled std; must not explode.
    assert cohens_d([1.0, 1.0], [2.0, 2.0]) == 0.0
