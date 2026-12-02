"""How much would the 2011 risk scores inflate the results?

The 2011 national assessment scored each system's risk. Those scores predict
advisories well, but a brand-new system would never have one, so the tool
cannot use them. This shows the gap we gave up on purpose.
"""
import numpy as np
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold

from water4life.cox import cox_fit, prep
from water4life.features import FEATURES, LEAKY, load

d = load()
f = d.frame
X_leaky = f[FEATURES + LEAKY].astype(float).values
for name, X in [("Day-one features only (what we ship)", d.X), ("Plus 2011 risk scores (not available)", X_leaky)]:
    aucs = []
    for rep in range(5):
        p = np.zeros(len(d.y8))
        for tr, te in StratifiedGroupKFold(5, shuffle=True, random_state=rep).split(X, d.y8, d.groups):
            Xtr, Xte = prep(X[tr], X[te])
            p[te] = Xte @ cox_fit(Xtr, d.T[tr], d.E[tr])
        aucs.append(roc_auc_score(d.y8[d.eligible], p[d.eligible]))
    print(f"{name:40s} ROC AUC {np.mean(aucs):.2f}")
