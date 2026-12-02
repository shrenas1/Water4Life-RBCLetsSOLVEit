"""Does a new treatment plant reset the clock?

For communities with a completed new or replacement plant (tagged by hand in
data/plant_projects.csv), take the first advisory lift from 2016 on as the
rebuild year and check whether a new advisory followed.
"""
import pandas as pd
import duckdb

from water4life.features import DEFAULT_DB, load

d = load()
f = d.frame
con = duckdb.connect(str(DEFAULT_DB), read_only=True)
a = con.execute("select system_number, dwa_set_date, lifted_date, is_duplicate from advisories").df()
a = a[~a.is_duplicate.fillna(False)]
a["y"] = pd.to_datetime(a.dwa_set_date).dt.year
a["ly"] = pd.to_datetime(a.lifted_date).dt.year

REBUILT_BANDS = [138, 140, 151, 155, 188, 195, 203, 205, 234, 235]  # from plant_projects.csv tagging
spells = []
for _, r in f[f.band_number.isin(REBUILT_BANDS)].iterrows():
    s = a[a.system_number == r.system_number].sort_values("y")
    lifts = s.ly.dropna()
    lifts = lifts[lifts >= 2016]
    if lifts.empty:
        continue
    ry = int(lifts.min())
    nxt = s[s.y > ry].y
    spells.append(dict(system=r.system_number, rebuild_year=ry, new_advisory=int(not nxt.empty),
                       years_to_next=(int(nxt.min()) - ry) if not nxt.empty else None))
sp = pd.DataFrame(spells)
print(sp.to_string(index=False))
within2 = (sp.years_to_next.fillna(99) <= 2).sum()
print(f"\n{len(sp)} rebuilt systems, {sp.new_advisory.sum()} had a new advisory, {within2} within 2 years")
