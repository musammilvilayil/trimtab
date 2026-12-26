"""The SHAP values and the stability score, checked with a small made-up model where the exact answer is known."""

from itertools import combinations
from math import factorial

import numpy as np

from app.reasons import Plan, agreement, distinct_rows, shap_samples, stability

RNG = np.random.default_rng(0)
BACKGROUND = RNG.normal(size=(30, 6))


def model(X):
    """Two classes, with interactions between columns. Works on the first columns if the table is narrower."""
    X = np.nan_to_num(np.pad(X, ((0, 0), (0, 6 - X.shape[1]))))
    z = 1.6 * X[:, 0] - 0.9 * X[:, 1] + 0.7 * X[:, 0] * X[:, 2] + 0.5 * np.abs(X[:, 3]) + 0.3 * X[:, 4] * X[:, 5]
    p = 1 / (1 + np.exp(-z))
    return np.column_stack([1 - p, p])


def exact_shap(x, background):
    """The textbook formula: every column added to every possible set of the others."""
    d = len(x)

    def value(present):
        rows = background.copy()
        rows[:, list(present)] = x[list(present)]
        return model(rows)[:, 1].mean()

    values = np.zeros(d)
    for j in range(d):
        others = [c for c in range(d) if c != j]
        for size in range(d):
            for group in combinations(others, size):
                weight = factorial(size) * factorial(d - size - 1) / factorial(d)
                values[j] += weight * (value(group + (j,)) - value(group))
    return values


def test_average_of_samples_is_the_exact_shap_value():
    x = np.array([1.2, -0.4, 0.8, -1.5, 0.6, 1.1])
    plan = Plan.draw(1, 6000, BACKGROUND, np.random.default_rng(1))
    values, _ = shap_samples(model, x[None], plan, np.arange(6))
    assert np.abs(values[0, :, :, 1].mean(axis=0) - exact_shap(x, BACKGROUND)).max() < 0.006


def test_each_sample_adds_up_to_the_prediction_even_with_cut_columns_and_gaps():
    X = RNG.normal(size=(5, 6))
    X[0, 1] = np.nan
    plan = Plan.draw(5, 4, BACKGROUND, np.random.default_rng(2))
    columns = np.array([0, 1, 2, 3])
    values, calls = shap_samples(model, X, plan, columns)
    change = model(X[:, columns])[:, None] - model(plan.background[..., columns].reshape(-1, 4)).reshape(5, 4, 2)
    assert np.allclose(values.sum(axis=2), change)
    assert not values[:, :, 4:].any()
    assert calls <= 5 * 4 * 2 * 5


def test_repeated_rows_are_only_predicted_once():
    rows = np.array([[1, np.nan], [2, 3], [1, np.nan], [2, 3], [2, 4]])
    unique, back = distinct_rows(rows)
    assert len(unique) == 3
    assert np.array_equal(unique[back], rows, equal_nan=True)


def test_stability_score_matches_what_really_happens_on_a_second_run():
    X = np.random.default_rng(3).normal(size=(60, 6))
    predicted, actual = [], []
    for seed in range(4):
        both = [shap_samples(model, X, Plan.draw(60, 16, BACKGROUND, np.random.default_rng([seed, run])), np.arange(6))[0][..., 1] for run in (0, 1)]
        predicted += [stability(samples, 3)["score"] for samples in both[0]]
        # The score speaks of two runs of 8 samples, so compare two separate runs of 8.
        actual += list(agreement(both[0][:, :8].mean(axis=1), both[1][:, :8].mean(axis=1), 3))
    assert abs(np.mean(predicted) - np.mean(actual)) < 0.04
    assert np.corrcoef(predicted, actual)[0, 1] > 0.2


def test_a_column_that_is_not_used_is_never_a_reason():
    values = np.zeros((8, 5))
    values[:, 0] = 0.2
    result = stability(values, 3)
    assert result["in_top"].tolist() == [1, 0, 0, 0, 0]


def test_agreement_weighs_reasons_by_size_and_notices_a_change_of_direction():
    a = np.array([0.40, 0.20, 0.02, 0.01])
    assert agreement(a, a, 3) == 1
    assert agreement(a, np.array([0.40, 0.20, 0.01, 0.02]), 3) > 0.95  # the two tiny reasons swapped
    assert agreement(a, np.array([-0.40, 0.20, 0.02, 0.01]), 3) < 0.4  # the main reason turned around
    assert agreement(a, np.array([0, 0, 0, 0.5]), 3) == 0
