"""Independent HP reference and Beveridge unit checks."""
from pathlib import Path
import runpy
import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def labor(tmp_path, monkeypatch):
    monkeypatch.setenv("OUTPUT_ROOT", str(tmp_path))
    return runpy.run_path(str(Path(__file__).parents[1] / "Technical/beveridge_analysis.py"))


@pytest.mark.parametrize("n", [1, 2, 3, 4, 17, 80])
def test_hp_dense_reference(n, labor):
    values = np.sin(np.arange(n))
    D = np.diff(np.eye(n), n=2, axis=0)
    expected = np.linalg.solve(np.eye(n) + 1600 * D.T @ D, values)
    trend, cycle = labor["hp_filter"](values, 1600)
    np.testing.assert_allclose(trend, expected, atol=2e-11)
    np.testing.assert_allclose(cycle + trend, values, atol=1e-12)


def test_affine_invariant(labor):
    values = np.arange(60) * 2 + 3
    trend, cycle = labor["hp_filter"](values)
    np.testing.assert_allclose(cycle, 0, atol=1e-7)


@pytest.mark.parametrize("v,s", [([1, 2, 3, 4], -1), ([1, np.nan, 3, 4], 1)])
def test_invalid_inputs(v, s, labor):
    with pytest.raises(ValueError):
        labor["hp_filter"](np.array(v), s)


@pytest.mark.parametrize("people,expected", [(4, 1.5), (0, np.nan), (None, np.nan)])
def test_ratio_of_counts(people, expected, labor):
    def frame(values):
        return pd.DataFrame(dict(date=pd.Timestamp("2020-01-01"),
                                 series_id=list(values), value=list(values.values())))
    j = frame(dict(JTSJOR=3, JTSJOL=6))
    e = frame(dict(UNRATE=6) if people is None else dict(UNRATE=6, UNEMPLOY=people))
    row = labor["build_beveridge_data"](j, e).iloc[0]
    assert row.vacancy_rate == 3 and row.unemployment_rate == 6
    np.testing.assert_allclose(row.vu_ratio, expected)
