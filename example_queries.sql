-- Open in Python:  import duckdb; con = duckdb.connect('water4life.duckdb', read_only=True)
--                  df = con.sql("SELECT * FROM system_features").df()

-- 1. Model table for the first model (133 Ontario systems, target = ltdwa)
SELECT * FROM system_features;

-- 2. Class balance (expect 87 no / 46 yes)
SELECT ltdwa, COUNT(*) FROM system_features GROUP BY ltdwa;

-- 3. Leakage-masked version: drop systems whose advisory was running when risk was scored
SELECT * FROM system_features WHERE NOT pre2011_mask;

-- 4. Every advisory with its system and community (band number as second layer)
SELECT a.advisory_id, a.region, c.community_name, a.system_number, w.system_type,
       w.in_2011_assessment, a.dwa_set_date, a.lifted_date, a.duration_years, a.cause_tags
FROM advisories a
LEFT JOIN water_systems w USING (system_number)
JOIN communities c ON c.band_number = a.band_number
ORDER BY a.duration_years DESC;

-- 5. Ontario advisories that don't reach a 2011 system, and why
SELECT w.system_type, w.expanded_scope, w.population_band, COUNT(*) AS n
FROM advisories a JOIN water_systems w USING (system_number)
WHERE a.region = 'ON' AND NOT w.in_2011_assessment
GROUP BY ALL ORDER BY n DESC;

-- 6. Community-specific water projects for a band (regional copies removed)
SELECT project_name, status, plant_flag, investment_cad
FROM infra_projects
WHERE band_number = 239 AND is_water AND NOT regional_delivery;   -- 239 = Neskantaga
