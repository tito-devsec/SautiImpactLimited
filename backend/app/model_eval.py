"""Chronological held-out evaluation. Candidate forecasts never auto-replace the baseline."""

from math import ceil
from statistics import mean

from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def features(values, t):
    return [values[t - 1], values[t - 7], mean(values[t - 7 : t]), mean(values[t - 14 : t])]


def fit(values):
    model = make_pipeline(StandardScaler(), Ridge(alpha=1.0))
    model.fit([features(values, t) for t in range(14, len(values))], values[14:])
    return model


def evaluate(values, horizon=7):
    if (
        len(values) < 56
        or len(values) > 366
        or not 1 <= horizon <= 14
        or not all(type(v) is int and 0 <= v <= 2_000_000 for v in values)
    ):
        raise ValueError("56-366 complete service days are required")
    if not any(values):
        raise ValueError("No observed demand")
    base_errors = []
    model_errors = []
    for t in range(len(values) - 14, len(values)):
        baseline = sum(i * v for i, v in enumerate(values[t - 28 : t], 1)) / 406
        candidate = max(0, float(fit(values[:t]).predict([features(values, t)])[0]))
        base_errors.append(abs(baseline - values[t]))
        model_errors.append(abs(candidate - values[t]))
    baseline_mae = mean(base_errors)
    model_mae = mean(model_errors)
    history = list(values)
    model = fit(history)
    projection = []
    ceiling = max(values) * 2
    # A one-step holdout evaluates one-step accuracy only; future recursive projection is experimental.
    for _ in range(horizon):
        estimate = min(ceiling, max(0, float(model.predict([features(history, len(history))])[0])))
        prediction = ceil(estimate)
        projection.append(prediction)
        history.append(prediction)
    return dict(
        observations=len(values),
        holdout=14,
        baseline_mae=baseline_mae,
        ridge_mae=model_mae,
        candidate_improves=bool(baseline_mae > 0 and model_mae <= baseline_mae * 0.9),
        projection=projection,
        model="ridge-lag-v1",
        auto_promote=False,
    )
