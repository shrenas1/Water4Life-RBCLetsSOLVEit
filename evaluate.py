"""Reproduce the headline results.

    python -m water4life.evaluate

Grouped cross-validation (a community is never in both train and test),
5 folds x 5 repeats, scored only on systems our records can label.
"""
import argparse
import json

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold

from .cox import baseline_cumhazard, cox_fit, prep, risk_within
from .features import DEFAULT_DB, HORIZON, load


def grouped_folds(d, seed):
    return StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed).split(d.X, d.y8, d.groups)


def cross_validate(d, repeats=5):
    """Out-of-fold scores for the original yes/no setup and the survival model."""
    n = len(d.y8)
    P = {"baseline_lr": np.zeros((repeats, n)), "cox": np.zeros((repeats, n))}
    prob = np.zeros((repeats, n))
    for rep in range(repeats):
        for tr, te in grouped_folds(d, rep):
            Xtr, Xte = prep(d.X[tr], d.X[te])
            lr = LogisticRegression(C=0.5, class_weight="balanced", max_iter=3000)
            P["baseline_lr"][rep, te] = lr.fit(Xtr, d.y8[tr]).predict_proba(Xte)[:, 1]
            b = cox_fit(Xtr, d.T[tr], d.E[tr])
            P["cox"][rep, te] = Xte @ b
            prob[rep, te] = risk_within(Xte, baseline_cumhazard(Xtr, d.T[tr], d.E[tr], b, HORIZON), b)
    return P, prob


def summarize(d, P, prob, n_boot=2000, seed=0):
    S = d.eligible
    out = {}
    for k, p in P.items():
        out[k] = {"roc_auc": float(np.mean([roc_auc_score(d.y8[S], r[S]) for r in p])),
                  "pr_auc": float(np.mean([average_precision_score(d.y8[S], r[S]) for r in p]))}
    # bootstrap on repeat-averaged ranks
    idx = np.where(S)[0]
    y = d.y8[idx]
    avg = {k: np.mean([pd.Series(r).rank().values for r in p], 0)[idx] for k, p in P.items()}
    rng = np.random.default_rng(seed)
    boots = {k: [] for k in P}
    wins = []
    for _ in range(n_boot):
        s = rng.integers(0, len(idx), len(idx))
        if y[s].sum() == 0:
            continue
        for k in P:
            boots[k].append(roc_auc_score(y[s], avg[k][s]))
        wins.append(boots["cox"][-1] > boots["baseline_lr"][-1])
    for k in P:
        lo, hi = np.percentile(boots[k], [2.5, 97.5])
        out[k]["roc_auc_95ci"] = [float(lo), float(hi)]
    out["cox_beats_baseline_share"] = float(np.mean(wins))
    pc = prob.mean(0)[idx]
    thirds = pd.qcut(pd.Series(pc).rank(method="first"), 3, labels=["low", "mid", "high"])
    cal = pd.DataFrame({"third": thirds, "pred": pc, "obs": y}).groupby("third", observed=True).agg(
        systems=("obs", "size"), predicted_rate=("pred", "mean"), actual_yes=("obs", "sum"))
    out["calibration"] = {"predicted_mean": float(pc.mean()), "actual_mean": float(y.mean()),
                          "by_third": cal.reset_index().to_dict("records")}
    out["counts"] = {"systems": int(len(d.y8)), "eligible": int(S.sum()),
                     "yes_within_8y": int(d.y8[S].sum()), "systems_with_advisory": int(d.E.sum())}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=DEFAULT_DB)
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--json", help="also write the results to this file")
    a = ap.parse_args()
    d = load(a.db)
    P, prob = cross_validate(d, a.repeats)
    r = summarize(d, P, prob)
    c = r["counts"]
    print(f"{c['systems']} systems, {c['systems_with_advisory']} with an advisory after build; "
          f"scored on {c['eligible']} eligible systems with {c['yes_within_8y']} yes cases\n")
    for k, name in [("baseline_lr", "Original yes/no logistic regression"), ("cox", "Survival model (Cox)")]:
        lo, hi = r[k]["roc_auc_95ci"]
        print(f"{name:38s} ROC AUC {r[k]['roc_auc']:.2f} (95% CI {lo:.2f}-{hi:.2f})   PR AUC {r[k]['pr_auc']:.2f}")
    print(f"\nCox beats the baseline in {r['cox_beats_baseline_share']:.0%} of bootstrap resamples")
    cal = r["calibration"]
    print(f"Calibration: predicted {cal['predicted_mean']:.1%} average 8-year risk, actual {cal['actual_mean']:.1%}")
    for row in cal["by_third"]:
        print(f"  {row['third']:>4} third: {row['systems']} systems, predicted {row['predicted_rate']:.1%}, actual yes {row['actual_yes']}")
    if a.json:
        json.dump(r, open(a.json, "w"), indent=2, default=str)


if __name__ == "__main__":
    main()
