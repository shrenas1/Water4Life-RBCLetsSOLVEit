"""Option 2: one row per system per year, predicting "does an advisory start next year?".

Chains the yearly probabilities into an 8-year risk so it can be scored on the
same question as the survival model.
"""
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold

from water4life.cox import prep
from water4life.features import END_YEAR, HORIZON, load

d = load()
f = d.frame


def person_years(idx):
    rows = []
    for i in idx:
        r = f.iloc[i]
        last = int(r.first_advisory) - 1 if r.event else END_YEAR - 1
        for yr in range(int(r.construction_year), last + 1):
            rows.append((i, yr - r.construction_year, int(r.event and yr + 1 == r.first_advisory)))
    return np.array(rows)


aucs = []
for rep in range(5):
    p = np.zeros(len(d.y8))
    for tr, te in StratifiedGroupKFold(5, shuffle=True, random_state=rep).split(d.X, d.y8, d.groups):
        Xtr, Xte = prep(d.X[tr], d.X[te])
        R = person_years(tr)
        Z = np.column_stack([Xtr[np.searchsorted(tr, R[:, 0])], R[:, 1] / 10])
        m = LogisticRegression(C=0.5, class_weight="balanced", max_iter=3000).fit(Z, R[:, 2])
        surv = np.ones(len(te))
        for age in range(HORIZON):
            surv *= 1 - m.predict_proba(np.column_stack([Xte, np.full(len(te), age / 10)]))[:, 1]
        p[te] = 1 - surv
    aucs.append(roc_auc_score(d.y8[d.eligible], p[d.eligible]))
print(f"Yearly-rows model, 8-year ROC AUC {np.mean(aucs):.2f}")
