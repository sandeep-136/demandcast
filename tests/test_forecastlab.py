import numpy as np
import pytest
from fastapi.testclient import TestClient

from app import data, evaluate, models
from app.main import app

client = TestClient(app)
WEEK = np.array([0, -8, -6, -4, 4, 18, 24], float)


def periodic(n, base=100.0):
    return base + WEEK[np.arange(n) % 7]


def test_naive_and_seasonal_naive():
    y = np.arange(1.0, 15.0)
    assert list(models.forecast("naive", y, 3)) == [14, 14, 14]
    assert list(models.forecast("snaive", y, 9)) == [8, 9, 10, 11, 12, 13, 14, 8, 9]


def test_moving_average_uses_last_seven():
    y = np.concatenate([np.zeros(20), np.full(7, 70.0)])
    assert models.forecast("mavg", y, 2).tolist() == [70.0, 70.0]


def test_regression_recovers_trend_plus_weekday_exactly():
    t = np.arange(140)
    y = 50 + 0.5 * t + WEEK[t % 7]
    f = models.forecast("reg", y, 14)
    want = 50 + 0.5 * np.arange(140, 154) + WEEK[np.arange(140, 154) % 7]
    assert np.allclose(f, want, atol=1e-6)


def test_holt_winters_close_on_clean_weekly_series():
    y = periodic(140)
    f = models.forecast("hw", y, 14)
    assert np.max(np.abs(f - periodic(154)[140:])) < 1.0


def test_ses_is_flat():
    f = models.forecast("ses", np.array([5.0, 7, 6, 8, 7, 9, 8, 10]), 5)
    assert len(set(f.tolist())) == 1


def test_forecasts_do_not_go_negative():
    y = np.linspace(100, 1, 60)
    for name in models.METHODS:
        assert models.forecast(name, y, 30).min() >= 0


@pytest.mark.parametrize("name", list(models.METHODS))
def test_no_leakage_future_values_do_not_change_forecast(name):
    y = data.make("shift", 3)
    o = evaluate.origins(len(y))[2]
    a = models.forecast(name, y[:o], 14)
    y2 = y.copy()
    y2[o:] = 9999.0
    b = models.forecast(name, y2[:o], 14)
    assert np.array_equal(a, b)


def test_backtest_origins_and_shapes():
    y = data.make("steady", 1)
    o = evaluate.origins(len(y))
    assert o == [126, 140, 154, 168, 182, 196]
    bt = evaluate.backtest(y)
    assert set(bt) == set(models.METHODS)
    assert all(len(v["forecasts"]) == 6 and len(v["forecasts"][0]) == 14 for v in bt.values())


def test_seasonal_naive_beats_naive_on_weekly_data():
    s = evaluate.summary(evaluate.backtest(data.make("steady", 2)))
    assert s["snaive"]["mae"] < s["naive"]["mae"]


def test_generator_is_deterministic_and_kinds_differ():
    assert np.array_equal(data.make("spiky", 4), data.make("spiky", 4))
    assert not np.array_equal(data.make("steady", 4), data.make("spiky", 4))


def test_smape_known_value():
    assert evaluate.smape(np.array([100.0]), np.array([50.0])) == pytest.approx(66.666, abs=0.01)


def test_api_run_and_validation():
    r = client.get("/api/run?kind=trend&seed=2").json()
    assert len(r["series"]) == 210 and len(r["origins"]) == 6 and set(r["results"]) == set(models.METHODS)
    assert client.get("/api/run?kind=nope").status_code == 400


def test_api_paste_ok_and_errors():
    txt = ", ".join(str(round(v)) for v in periodic(70))
    r = client.post("/api/paste", json={"text": txt, "period": 7})
    assert r.status_code == 200
    j = r.json()
    assert j["best"] in models.METHODS and len(j["next"]) == j["horizon"]
    assert client.post("/api/paste", json={"text": "1 2 3"}).status_code == 400
    assert client.post("/api/paste", json={"text": "a b c"}).status_code == 400
    assert client.post("/api/paste", json={"text": txt, "period": 5}).status_code == 400
    assert client.post("/api/paste", json={"text": "nan " * 50}).status_code == 400


def test_health_and_benchmark():
    assert client.get("/api/health").json()["ok"] is True
    b = client.get("/api/benchmark").json()
    assert set(b["by_kind"]) == set(data.KINDS)
