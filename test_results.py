"""Regression tests: the numbers in the presentation and summary must still come out."""
import pytest

from water4life.evaluate import cross_validate, summarize
from water4life.features import load
from water4life.risk_check import RiskModel


@pytest.fixture(scope="module")
def results():
    d = load()
    P, prob = cross_validate(d, repeats=5)
    return summarize(d, P, prob, n_boot=500)


def test_survival_model_beats_baseline(results):
    assert results["cox"]["roc_auc"] == pytest.approx(0.84, abs=0.01)
    assert results["baseline_lr"]["roc_auc"] == pytest.approx(0.78, abs=0.01)


def test_calibrated(results):
    cal = results["calibration"]
    assert cal["predicted_mean"] == pytest.approx(cal["actual_mean"], abs=0.01)
    assert cal["by_third"][-1]["actual_yes"] == 7


def test_risk_check_examples():
    m = RiskModel()
    high, reasons = m.score("surface", "level1", 500, 52.5, -94.3, far_north=True)
    low, _ = m.score("ground", "level2", 30, 44.5, -78)
    assert 0.65 < high < 0.80 and low < 0.03
    assert "basic treatment" in reasons
