"""Cox proportional hazards model with an L2 penalty, written from scratch.

Small and dependency-light on purpose: with 133 systems and 44 events we
wanted every step visible and testable.
"""
import numpy as np
from scipy.optimize import minimize
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler


def prep(train, test):
    """Impute and scale using the training rows only, then apply to both."""
    imp = SimpleImputer(strategy="median").fit(train)
    sc = StandardScaler().fit(imp.transform(train))
    return sc.transform(imp.transform(train)), sc.transform(imp.transform(test))


def _risk_sets(T):
    """For each row, the index (in descending-time order) of the last row still at risk at its time.

    Rows with tied times share one risk set (Breslow's method), so the fit does not
    depend on the order rows arrive in.
    """
    o = np.argsort(-T, kind="stable")
    Ts = T[o]
    # last position whose time is >= Ts[i]: everything up to the end of its tie block
    last = np.searchsorted(-Ts, -Ts, side="right") - 1
    return o, last


def neg_log_partial_likelihood(b, X, T, E, l2=1.0):
    o, last = _risk_sets(T)
    X, E = X[o], E[o]
    eta = X @ b
    mx = eta.max()
    log_risk_set = np.log(np.cumsum(np.exp(eta - mx))[last]) + mx
    return -np.sum(E * (eta - log_risk_set)) + l2 * b @ b


def gradient(b, X, T, E, l2=1.0):
    o, last = _risk_sets(T)
    X, E = X[o], E[o]
    eta = X @ b
    w = np.exp(eta - eta.max())
    cw = np.cumsum(w)[last][:, None]
    cx = np.cumsum(w[:, None] * X, 0)[last]
    return -np.sum(E[:, None] * (X - cx / cw), 0) + 2 * l2 * b


def cox_fit(X, T, E, l2=1.0):
    """Return coefficients. Higher X @ beta means higher risk."""
    res = minimize(neg_log_partial_likelihood, np.zeros(X.shape[1]), args=(X, T, E, l2),
                   jac=gradient, method="L-BFGS-B")
    return res.x


def baseline_cumhazard(X, T, E, b, t):
    """Breslow estimate of the baseline cumulative hazard at time t."""
    eta = X @ b
    H0 = 0.0
    for tt in np.unique(T[(E == 1) & (T <= t)]):
        d = ((T == tt) & (E == 1)).sum()
        H0 += d / np.exp(eta[T >= tt]).sum()
    return H0


def risk_within(X_new, H0, b):
    """Probability of a first advisory within the horizon used for H0."""
    return 1 - np.exp(-H0 * np.exp(X_new @ b))
