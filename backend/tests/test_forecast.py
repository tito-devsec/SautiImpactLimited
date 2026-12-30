import json
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

from app.common import today
from app.planning import Plan, Series, backtest, plan


def test_baseline():
    folder = Path(__file__).parent / "fixtures"
    p = Plan(**json.loads((folder / "forecast.json").read_text()))
    assert plan(p)["uncovered"] == 200
    p.days[-1].complete = False
    assert plan(p)["state"] == "review"
    metrics = backtest(Series(**json.loads((folder / "backtest.json").read_text())))
    assert metrics["folds"] == 7 and not metrics["auto_promote"]


def test_daily_forecast(c, school):
    path = school["url"] + "/inventory/"

    def post(endpoint, **kw):
        r = c.post(
            path + endpoint, json=kw, headers={**school["matron"], "Idempotency-Key": str(uuid4())}
        )
        assert r.is_success, r.text

    def read():
        return c.get(path + "forecast", headers=school["head"]).json()

    assert read()["reason"] == "stale_history"
    for i in range(7, 0, -1):
        d = str(today() - timedelta(days=i))
        if i == 7:
            post("movements", kind="opening", units=485, day=d)
        post("movements", kind="issue", units=35, day=d)
        post("close-day", day=d, open=True, unmet=5)
    result = read()
    assert result["coverage"] == 6 and result["gross_gap"] == 320 and result["provisional"]
