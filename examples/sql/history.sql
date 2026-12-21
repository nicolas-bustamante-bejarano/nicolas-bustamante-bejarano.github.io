-- Independent example with sample data. Run sqlite3 -bail :memory: < history.sql
-- Each version replaces a full year's location list for one policy.
PRAGMA foreign_keys = ON;
CREATE TEMP TABLE policy_version (
  source TEXT NOT NULL,
  policy_id INTEGER NOT NULL,
  policy_year INTEGER NOT NULL,
  revision INTEGER NOT NULL,
  PRIMARY KEY (source, policy_id, policy_year, revision)
);
CREATE TEMP TABLE location (
  source TEXT NOT NULL,
  policy_id INTEGER NOT NULL,
  policy_year INTEGER NOT NULL,
  revision INTEGER NOT NULL,
  location_id INTEGER NOT NULL,
  PRIMARY KEY (source, policy_id, policy_year, revision, location_id),
  FOREIGN KEY (source, policy_id, policy_year, revision)
    REFERENCES policy_version(source, policy_id, policy_year, revision)
);
INSERT INTO policy_version VALUES
  ('A', 101, 2023, 1), ('A', 101, 2024, 1),
  ('A', 101, 2024, 2), ('A', 101, 2025, 1);
INSERT INTO location VALUES
  ('A', 101, 2023, 1, 10), ('A', 101, 2024, 1, 10),
  ('A', 101, 2024, 2, 20), ('A', 101, 2024, 2, 30),
  ('A', 101, 2025, 1, 30);

-- Ranking versions before the join keeps every location on a selected version.
CREATE TEMP VIEW ranked_versions AS
SELECT *,
  ROW_NUMBER() OVER (
    PARTITION BY source, policy_id ORDER BY policy_year DESC, revision DESC
  ) AS latest_overall,
  ROW_NUMBER() OVER (
    PARTITION BY source, policy_id, policy_year ORDER BY revision DESC
  ) AS latest_in_year
FROM policy_version;

CREATE TEMP VIEW latest_only AS
SELECT source, policy_id, policy_year, revision, location_id
FROM ranked_versions JOIN location USING (source, policy_id, policy_year, revision)
WHERE latest_overall = 1;

CREATE TEMP VIEW location_history AS
SELECT source, policy_id, policy_year, revision, location_id
FROM ranked_versions JOIN location USING (source, policy_id, policy_year, revision)
WHERE latest_in_year = 1;

SELECT 'Latest only' AS strategy, COUNT(DISTINCT policy_year) AS years,
       COUNT(*) AS location_rows FROM latest_only
UNION ALL
SELECT 'Latest per year', COUNT(DISTINCT policy_year), COUNT(*) FROM location_history;
SELECT * FROM location_history ORDER BY source, policy_id, policy_year, location_id;
