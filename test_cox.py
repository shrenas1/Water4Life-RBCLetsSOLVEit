import numpy as np
from scipy.optimize import approx_fprime

from water4life.cox import (baseline_cumhazard, cox_fit, gradient, neg_log_partial_likelihood,
                            prep, risk_within)


def synthetic(n=400, seed=0):
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(n, 3))
    true_beta = np.array([1.0, -0.7, 0.0])
    T = np.ceil(rng.exponential(10 / np.exp(X @ true_beta)))   # integer years, lots of ties
    C = rng.integers(5, 30, n)
    E = (T <= C).astype(int)
    return X, np.minimum(T, C).astype(float), E, true_beta


def test_recovers_signs():
    X, T, E, true_beta = synthetic()
    b = cox_fit(X, T, E, l2=0.01)
    assert b[0] > 0.5 and b[1] < -0.3 and abs(b[2]) < 0.2


def test_gradient_matches_numerical():
    X, T, E, _ = synthetic(100)
    b = np.array([0.3, -0.2, 0.1])
    num = approx_fprime(b, neg_log_partial_likelihood, 1e-6, X, T, E)
    assert np.allclose(gradient(b, X, T, E), num, atol=1e-3)


def test_fit_does_not_depend_on_row_order():
    X, T, E, _ = synthetic()
    p = np.random.default_rng(1).permutation(len(T))
    assert np.allclose(cox_fit(X, T, E), cox_fit(X[p], T[p], E[p]), atol=1e-8)


def test_risk_is_a_probability_and_grows_with_time():
    X, T, E, _ = synthetic()
    b = cox_fit(X, T, E)
    r4 = risk_within(X, baseline_cumhazard(X, T, E, b, 4), b)
    r8 = risk_within(X, baseline_cumhazard(X, T, E, b, 8), b)
    assert ((r4 >= 0) & (r8 <= 1)).all() and (r8 >= r4).all()


def test_prep_uses_training_rows_only():
    train = np.array([[0.0], [2.0]])
    test = np.array([[100.0]])
    tr, te = prep(train, test)
    assert np.allclose(tr.ravel(), [-1, 1]) and te[0, 0] == 99.0
