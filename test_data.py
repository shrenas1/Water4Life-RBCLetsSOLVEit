from sklearn.model_selection import StratifiedGroupKFold

from water4life.features import FEATURES, LEAKY, load

d = load()


def test_counts_match_the_presentation():
    assert len(d.y8) == 133
    assert d.E.sum() == 44
    assert d.eligible.sum() == 118
    assert d.y8[d.eligible].sum() == 9


def test_no_2011_risk_scores_in_features():
    assert not set(FEATURES) & set(LEAKY)


def test_no_community_in_both_train_and_test():
    for rep in range(5):
        for tr, te in StratifiedGroupKFold(5, shuffle=True, random_state=rep).split(d.X, d.y8, d.groups):
            assert not set(d.groups[tr]) & set(d.groups[te])


def test_times_are_valid():
    assert (d.T >= 0).all()
    assert ((d.y8 == 1) <= (d.E == 1)).all()
