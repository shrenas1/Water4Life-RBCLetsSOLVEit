"""Load the Water4Life database and build the model table.

Every feature here is known on the day a water system opens. The 2011 risk
scores are deliberately left out: a brand-new system would not have them.
"""
from dataclasses import dataclass
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

END_YEAR = 2024        # last year of advisory follow-up
HORIZON = 8            # the tool answers "an advisory within 8 years of being built?"
RECORDS_START = 1995   # earliest advisory start our records can see

FEATURES = ["construction_year", "treat_level", "src_surface", "src_gudi", "src_ground",
            "km_nearest_city", "latitude", "longitude", "far_north", "systems_in_band"]
LEAKY = ["source_risk", "design_risk", "operations_risk", "reporting_risk",
         "operator_risk", "final_risk"]   # never allowed into FEATURES

TREATMENT_LEVEL = {"None": 0, "System": 0.5, "Level I": 1, "Level II": 2, "Level III": 3}
DEFAULT_DB = Path(__file__).resolve().parents[2] / "data" / "water4life.duckdb"


@dataclass
class ModelData:
    frame: pd.DataFrame   # one row per water system
    X: np.ndarray         # features, in FEATURES order
    T: np.ndarray         # years from build to first advisory (or to END_YEAR if none)
    E: np.ndarray         # 1 if an advisory started after the build, else 0
    y8: np.ndarray        # 1 if that advisory started within HORIZON years
    groups: np.ndarray    # band (community) number, used to group the CV folds
    eligible: np.ndarray  # systems whose 8-year window our records can actually see


def load(db_path=DEFAULT_DB) -> ModelData:
    con = duckdb.connect(str(db_path), read_only=True)
    f = con.execute("select * from system_features order by system_number").df()
    a = con.execute("select system_number, dwa_set_date, is_duplicate from advisories").df()
    con.close()

    a = a[~a.is_duplicate.fillna(False)].copy()
    a["year"] = pd.to_datetime(a.dwa_set_date).dt.year
    m = a.merge(f[["system_number", "construction_year"]], on="system_number")
    first = m[m.year >= m.construction_year].groupby("system_number").year.min()

    f["first_advisory"] = f.system_number.map(first)
    f["event"] = f.first_advisory.notna().astype(int)
    f["T"] = np.where(f.event == 1, f.first_advisory - f.construction_year,
                      END_YEAR - f.construction_year).astype(float)
    f["y8"] = ((f.event == 1) & (f["T"] <= HORIZON)).astype(int)
    f["src_surface"] = (f.water_source == "Surface Water").astype(int)
    f["src_gudi"] = (f.water_source == "Groundwater GUDI").astype(int)
    f["src_ground"] = (f.water_source == "Groundwater").astype(int)
    f["treat_level"] = f.treatment_class.map(TREATMENT_LEVEL)
    f["far_north"] = f.far_north.astype(float)

    return ModelData(
        frame=f,
        X=f[FEATURES].astype(float).values,
        T=f["T"].values,
        E=f.event.values,
        y8=f.y8.values,
        groups=f.band_number.values,
        eligible=(f.construction_year.values + HORIZON >= RECORDS_START),
    )
