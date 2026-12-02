"""Risk check for a new water system.

    python -m water4life.risk_check --source surface --treatment level1 \
        --km-city 500 --lat 52.5 --lon -94.3 --far-north

Prints the chance of a long-term drinking water advisory within 8 years of the
system being built, and the three features pushing hardest toward that answer.
Uses only what is known on the day a system opens.
"""
import argparse

import numpy as np
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler

from .cox import baseline_cumhazard, cox_fit, risk_within
from .features import DEFAULT_DB, FEATURES, HORIZON, TREATMENT_LEVEL, load

TREATMENT = {"none": "None", "system": "System", "level1": "Level I", "level2": "Level II", "level3": "Level III"}

# plain-English reason for each feature, depending on whether this system sits below or above average
WORDS = {"construction_year": ("older build", "newer build"),
         "treat_level": ("basic treatment", "stronger treatment"),
         "src_surface": ("not surface water", "surface water source"),
         "src_gudi": ("not GUDI groundwater", "GUDI groundwater source"),
         "src_ground": ("not groundwater", "groundwater source"),
         "km_nearest_city": ("close to a city", "far from a city"),
         "latitude": ("southern location", "northern location"),
         "longitude": ("western location", "eastern location"),
         "far_north": ("not far north", "far north region"),
         "systems_in_band": ("few systems in the community", "many systems in the community")}


class RiskModel:
    """Cox model fit on every system, ready to score new ones."""

    def __init__(self, db_path=DEFAULT_DB):
        d = load(db_path)
        self.imp = SimpleImputer(strategy="median").fit(d.X)
        self.sc = StandardScaler().fit(self.imp.transform(d.X))
        self.Xs = self.sc.transform(self.imp.transform(d.X))
        self.beta = cox_fit(self.Xs, d.T, d.E)
        self.H0 = baseline_cumhazard(self.Xs, d.T, d.E, self.beta, HORIZON)

    def score(self, source, treatment, km_city, lat, lon, built=2008, far_north=False, systems_in_community=1):
        row = np.array([[built, TREATMENT_LEVEL[TREATMENT[treatment]], source == "surface", source == "gudi",
                         source == "ground", km_city, lat, lon, far_north, systems_in_community]], dtype=float)
        z = self.sc.transform(self.imp.transform(row))[0]
        risk = float(risk_within(z, self.H0, self.beta))
        avg = float(np.mean(risk_within(self.Xs, self.H0, self.beta)))
        contrib = z * self.beta
        order = np.argsort(-contrib) if risk > avg else np.argsort(contrib)
        reasons = [WORDS[FEATURES[i]][int(z[i] > 0)] for i in order[:3]]
        return risk, reasons


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--source", choices=["surface", "gudi", "ground"], required=True)
    p.add_argument("--treatment", choices=list(TREATMENT), required=True)
    p.add_argument("--km-city", type=float, required=True, help="straight-line km to the nearest regional city")
    p.add_argument("--lat", type=float, required=True)
    p.add_argument("--lon", type=float, required=True)
    p.add_argument("--built", type=int, default=2008)
    p.add_argument("--far-north", action="store_true", help="latitude 50.5 or higher")
    p.add_argument("--systems-in-community", type=int, default=1)
    p.add_argument("--db", default=DEFAULT_DB)
    a = p.parse_args()
    risk, reasons = RiskModel(a.db).score(a.source, a.treatment, a.km_city, a.lat, a.lon, a.built,
                                          a.far_north, a.systems_in_community)
    print(f"\n8-year advisory risk: {risk:.0%}   [{'#' * round(risk * 40):<40}]")
    print("Main reasons:         " + ", ".join(reasons) + "\n")


if __name__ == "__main__":
    main()
