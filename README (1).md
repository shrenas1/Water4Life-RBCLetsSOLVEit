# Data

`water4life.duckdb` holds everything the model uses, built from four public sources and joined on ISC water system number (community / band number as the fallback join). It needs **DuckDB 2.0 or newer** to open.

| Table | Rows | Source |
|---|---|---|
| `communities` | First Nations communities with location, distance to the nearest regional city, far-north flag | [First Nations Locations](https://open.canada.ca/data/en/dataset/b6567c5c-8339-4055-99fa-63f92114d9e4) (ISC) |
| `water_systems` | Water systems with source, treatment class, build year and 2011 risk scores | National Assessment of First Nations Water and Wastewater Systems, Ontario roll-up (2011) |
| `advisories` | Long-term drinking water advisories with set and lift dates | ISC First Nations water advisory feature service ([LTDWA data](https://open.canada.ca/data/en/dataset/57b86ac5-e127-41bc-94b8-14b2d89aed0b)) |
| `infra_projects` | Water and wastewater infrastructure projects per community | [Indigenous Community Infrastructure](https://open.canada.ca/data/en/dataset/62155d6f-9167-4972-b77c-b90734b628dc) (ISC) |
| `system_features` | The model table: 133 Ontario systems, one row each | Built from the tables above |
| `sources` | Where and when each table was pulled | |

Other files:

- `schema.sql` documents every column.
- `example_queries.sql` has ready-to-run queries.
- `plant_projects.csv` is our hand-tagged list of new or replacement treatment plants, used in `poc/03_rebuilds.py`.

Notes on the data:

- The ISC advisory `OBJECTID` changed between pulls, so it is not stored; `advisory_id` is our own key.
- Advisory records are complete only from late 2015, so some systems counted as "no advisory" may have had one that was never recorded.
- `km_nearest_city` is a straight-line distance to the nearest of 14 regional cities, a proxy for remoteness.

Open it in Python:

```python
import duckdb
con = duckdb.connect("data/water4life.duckdb", read_only=True)
con.execute("select * from system_features").df()
```
