"""Check that the repository files still support the numbers quoted in the README."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import ansoft  # noqa: E402
import design_equations  # noqa: E402
from metrics import summarise  # noqa: E402


@pytest.fixture(scope="module")
def final():
    path = ansoft.RESULTS_DIR / f"{ansoft.FINAL_RUN}.planar"
    return ansoft.read_solution(path)


def test_final_solution_matches_saved_project(final):
    assert final.parameters == ansoft.design_parameters()


def test_sweep(final):
    assert len(final.frequency) == 45
    assert final.frequency[0] == pytest.approx(9e9)
    assert final.frequency[-1] == pytest.approx(11e9)


def test_headline_results(final):
    row = summarise(final)
    assert row["f_min_GHz"] == 10.0
    assert row["s11_10GHz_port_ref_dB"] == pytest.approx(-29.43, abs=0.01)
    assert row["s11_10GHz_50ohm_dB"] == pytest.approx(-31.50, abs=0.01)
    assert row["z0_10GHz_real_ohm"] == pytest.approx(50.24, abs=0.01)
    assert row["bandwidth_MHz"] == pytest.approx(398.5, abs=0.5)


def test_analytic_estimate():
    estimate = design_equations.patch()
    assert estimate["W"] * 1e3 == pytest.approx(11.62, abs=0.01)
    assert estimate["L"] * 1e3 == pytest.approx(8.86, abs=0.01)


def test_tuning_history():
    rows = ansoft.tuning_history()
    assert len(rows) == 63
    saved = [r["saved_solution"] for r in rows if r["saved_solution"]]
    assert saved == [s.run for s in ansoft.all_solutions()]
    assert rows[-1]["saved_solution"] == ansoft.FINAL_RUN
