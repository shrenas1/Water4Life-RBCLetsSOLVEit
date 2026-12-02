"""Do bigger models beat simple ones on 133 systems? Same grouped CV for every model."""
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from water4life.cox import cox_fit, prep
from water4life.features import load

d = load()
S = d.eligible
models = {
    "Logistic regression": lambda: LogisticRegression(C=0.5, class_weight="balanced", max_iter=3000),
    "Decision tree": lambda: DecisionTreeClassifier(max_depth=3, min_samples_leaf=5, class_weight="balanced", random_state=0),
    "Random forest": lambda: RandomForestClassifier(300, min_samples_leaf=3, class_weight="balanced", random_state=0),
    "XGBoost": lambda: XGBClassifier(n_estimators=200, max_depth=2, learning_rate=0.05, subsample=0.8,
                                     scale_pos_weight=10, eval_metric="logloss", random_state=0),
}
scores = {k: [] for k in list(models) + ["Survival model (Cox)"]}
for rep in range(5):
    P = {k: np.zeros(len(d.y8)) for k in scores}
    for tr, te in StratifiedGroupKFold(5, shuffle=True, random_state=rep).split(d.X, d.y8, d.groups):
        Xtr, Xte = prep(d.X[tr], d.X[te])
        for k, make in models.items():
            P[k][te] = make().fit(Xtr, d.y8[tr]).predict_proba(Xte)[:, 1]
        P["Survival model (Cox)"][te] = Xte @ cox_fit(Xtr, d.T[tr], d.E[tr])
    for k in scores:
        scores[k].append(roc_auc_score(d.y8[S], P[k][S]))
for k, v in sorted(scores.items(), key=lambda kv: -np.mean(kv[1])):
    print(f"{k:24s} ROC AUC {np.mean(v):.2f}")
