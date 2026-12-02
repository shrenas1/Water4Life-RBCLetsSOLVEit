-- Water4Life database schema (DuckDB). Water systems at the centre, band number as the second layer.

CREATE TABLE communities (
  band_number        INTEGER PRIMARY KEY,   -- ISC band number (aka community number)
  community_name     VARCHAR,
  province           VARCHAR,
  latitude           DOUBLE,                -- community point, NAD83 CSRS
  longitude          DOUBLE,
  km_nearest_city    DOUBLE,                -- straight-line km to nearest of 14 regional cities (proxy)
  far_north          BOOLEAN,               -- latitude >= 50.5
  in_locations_file  BOOLEAN                -- FALSE = only known from the infrastructure file
);

CREATE TABLE water_systems (
  system_number      INTEGER PRIMARY KEY,   -- ISC water system number
  band_number        INTEGER REFERENCES communities(band_number),
  system_name        VARCHAR,               -- 2011 assessment name where available
  system_type        VARCHAR,               -- public / semi-public / community / other (from advisory layer name)
  expanded_scope     BOOLEAN,               -- EXPANDED_SCOPE_IND from advisory layer
  population_band    VARCHAR,               -- collapsed: <=100, 101-500, 501-1000, 1001+, unknown
  in_2011_assessment BOOLEAN,
  water_source       VARCHAR,               -- 2011: Surface Water / Groundwater / Groundwater GUDI / MTA
  treatment_class    VARCHAR,
  construction_year  INTEGER,
  source_risk        DOUBLE,                -- 2011 component risk scores, 1 low to 10 high
  design_risk        DOUBLE,
  operations_risk    DOUBLE,
  reporting_risk     DOUBLE,
  operator_risk      DOUBLE,
  final_risk         DOUBLE,
  source_pdf_page    INTEGER
);

CREATE TABLE advisories (
  advisory_id        INTEGER PRIMARY KEY,   -- our surrogate key (ISC OBJECTID is not stable)
  system_number      INTEGER REFERENCES water_systems(system_number),  -- NULL where ISC used placeholder 0000
  band_number        INTEGER REFERENCES communities(band_number),
  region             VARCHAR,
  advisory_type      VARCHAR,               -- Boil water / Do not consume
  status             VARCHAR,               -- LTDWA (active) / LTDWA lifted / Deactivated
  is_active          BOOLEAN,
  dwa_set_date       DATE,
  ltdwa_set_date     DATE,                  -- always set date + 1 year
  lifted_date        DATE,
  duration_years     DOUBLE,                -- set to lifted, or to pull date if active
  is_baseline        BOOLEAN,               -- in Nov 2015 baseline
  project_phase      VARCHAR,
  homes_affected     INTEGER,
  buildings_affected INTEGER,
  population_band    VARCHAR,
  expanded_scope     BOOLEAN,
  corrective_measure VARCHAR,               -- ISC free text, known only after the fact
  fix_type           VARCHAR,               -- our 5-group coding (week 2)
  cause_tags         VARCHAR,               -- our 8-group coding, ';' separated (week 3)
  is_duplicate       BOOLEAN                -- TRUE = repeat record of the same advisory; exclude in counts
);

CREATE TABLE infra_projects (
  row_id             INTEGER PRIMARY KEY,
  project_number     VARCHAR,               -- repeats once per community a project serves
  band_number        INTEGER REFERENCES communities(band_number),  -- NULL for Tribal Councils / other orgs
  community_name     VARCHAR,
  community_type     VARCHAR,
  province           VARCHAR,
  category           VARCHAR,
  project_name       VARCHAR,
  description        VARCHAR,
  status             VARCHAR,               -- Completed / Ongoing
  investment_cad     DOUBLE,                -- only filled for completed projects (by ISC design)
  regional_delivery  BOOLEAN,               -- Additional Information 1 populated: copied Tribal Council row
  iicp_funded        BOOLEAN,
  is_water           BOOLEAN,
  plant_flag         BOOLEAN,               -- our keyword flag: treatment plant build/upgrade
  training_flag      BOOLEAN,
  year_in_name       INTEGER
);

CREATE TABLE sources (
  table_name VARCHAR, source VARCHAR, pulled VARCHAR, notes VARCHAR
);

-- One row per 2011 Ontario system: first model's unit of analysis
CREATE VIEW system_features AS
WITH adv AS (
  SELECT system_number,
         COUNT(*)                      AS n_ltdwa,
         MIN(dwa_set_date)             AS first_ltdwa_set,
         BOOL_OR(is_active)            AS any_active,
         BOOL_OR(advisory_type = 'Do not consume advisory') AS any_do_not_consume
  FROM advisories WHERE NOT is_duplicate AND system_number IS NOT NULL
  GROUP BY system_number
),
proj AS (
  SELECT band_number, COUNT(*) AS band_water_projects
  FROM infra_projects WHERE is_water AND NOT regional_delivery
  GROUP BY band_number
)
SELECT s.system_number, s.band_number, c.community_name,
       CASE WHEN adv.system_number IS NULL THEN 0 ELSE 1 END AS ltdwa,          -- target
       COALESCE(adv.n_ltdwa, 0) AS n_ltdwa,
       adv.first_ltdwa_set,
       COALESCE(adv.first_ltdwa_set < DATE '2011-01-01', FALSE) AS pre2011_mask,  -- risk scores leak for these
       s.water_source, s.treatment_class, s.construction_year, 2011 - s.construction_year AS age_2011,
       s.source_risk, s.design_risk, s.operations_risk, s.reporting_risk, s.operator_risk, s.final_risk,
       c.latitude, c.longitude, c.km_nearest_city, c.far_north,
       COUNT(*) OVER (PARTITION BY s.band_number) AS systems_in_band,
       COALESCE(proj.band_water_projects, 0) AS band_water_projects   -- leaky: do not use as model input
FROM water_systems s
JOIN communities c USING (band_number)
LEFT JOIN adv USING (system_number)
LEFT JOIN proj USING (band_number)
WHERE s.in_2011_assessment;
