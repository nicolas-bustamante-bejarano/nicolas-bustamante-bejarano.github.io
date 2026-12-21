-- FleetPlan | Rerunning a month of trips and preserving CPI release history
-- Run in a fresh SQLite session with: sqlite3 -bail :memory: < fleetplan.sql
-- All rows are invented. This local teaching example models a Databricks design.
-- Only temporary objects are created. Fares are in cents and CPI in tenths.
-- The source file has already been decoded and converted to NYC local timestamps.
-- For the demo, one batch atomically publishes both inputs for one observation month.

CREATE TEMP TABLE incoming_trip (
  pickup_local TEXT NOT NULL,
  fare_cents INTEGER NOT NULL
);

CREATE TEMP TABLE trip (
  month TEXT NOT NULL,
  pickup_local TEXT NOT NULL,
  fare_cents INTEGER NOT NULL
);

CREATE TEMP TABLE cpi (
  month TEXT NOT NULL,
  released TEXT NOT NULL,
  index_tenths INTEGER NOT NULL,
  PRIMARY KEY (month, released)
);

-- Treat a single insert into this view as the load operation.
-- The expected row count comes from an independent manifest. It is a guardrail,
-- not a substitute for a file checksum or a source completeness guarantee.
CREATE TEMP VIEW load_batch(month, expected_rows, released, index_tenths)
AS SELECT NULL, NULL, NULL, NULL WHERE 0;

CREATE TEMP TRIGGER publish_batch INSTEAD OF INSERT ON load_batch
BEGIN
  -- Check everything BEFORE deleting the current partition. RAISE(IGNORE)
  -- here skips the entire batch without modifying the destination tables.
  SELECT CASE WHEN
       NEW.expected_rows IS NOT (SELECT COUNT(*) FROM incoming_trip)
    OR NEW.expected_rows <= 0
    OR NEW.month IS NULL OR strftime('%Y-%m', NEW.month || '-01') IS NOT NEW.month
    OR NEW.released IS NULL OR date(NEW.released) IS NOT NEW.released
    OR typeof(NEW.index_tenths) <> 'integer' OR NEW.index_tenths <= 0
    OR EXISTS (
      SELECT 1 FROM incoming_trip
      WHERE datetime(pickup_local) IS NOT pickup_local
         OR substr(pickup_local, 1, 7) <> NEW.month
         OR typeof(fare_cents) <> 'integer'
    )
    OR EXISTS (
      SELECT 1 FROM cpi
      WHERE month = NEW.month AND released = NEW.released
        AND index_tenths <> NEW.index_tenths
    )
    THEN RAISE(IGNORE)
  END;

  -- Replacing the month preserves equal-looking trips without counting a retry twice.
  DELETE FROM trip WHERE month = NEW.month;
  INSERT INTO trip
  SELECT NEW.month, pickup_local, fare_cents FROM incoming_trip;

  -- Keep revisions. Replaying a known release with identical data is a no-op.
  INSERT INTO cpi VALUES (NEW.month, NEW.released, NEW.index_tenths)
  ON CONFLICT(month, released) DO NOTHING;
END;

-- Assertions fail loudly under the command above.
CREATE TEMP TABLE checks (
  test TEXT PRIMARY KEY,
  passed INTEGER NOT NULL CHECK (passed = 1)
);
CREATE TEMP TABLE watermark (expected_changes INTEGER NOT NULL);

-- A December trip makes an accidental whole-table replacement detectable.
INSERT INTO trip VALUES ('2025-12', '2025-12-30 21:00:00', 1100);
INSERT INTO incoming_trip VALUES
  ('2026-01-08 08:30:00', 1400),
  ('2026-01-08 08:30:00', 1400),
  ('2026-01-22 17:15:00', 2000);

INSERT INTO load_batch VALUES ('2026-01', 3, '2026-02-12', 3191);
INSERT INTO checks SELECT 'Initial January file loaded', COUNT(*) = 3 AND SUM(fare_cents) = 4800
  FROM trip WHERE month = '2026-01';

-- Load a revised CPI observation and retry that same batch.
INSERT INTO load_batch VALUES ('2026-01', 3, '2026-03-11', 3193);
INSERT INTO load_batch VALUES ('2026-01', 3, '2026-03-11', 3193);
INSERT INTO checks SELECT 'Retry preserves both equal-looking rides and the total',
  COUNT(*) = 3 AND SUM(fare_cents) = 4800
  AND SUM(pickup_local = '2026-01-08 08:30:00' AND fare_cents = 1400) = 2
  FROM trip WHERE month = '2026-01';
INSERT INTO checks SELECT 'December stayed intact', COUNT(*) = 1 AND SUM(fare_cents) = 1100
  FROM trip WHERE month = '2025-12';
INSERT INTO checks SELECT 'Each January CPI release appears exactly once',
  COUNT(*) = 2
  AND SUM(released = '2026-02-12' AND index_tenths = 3191) = 1
  AND SUM(released = '2026-03-11' AND index_tenths = 3193) = 1
  FROM cpi WHERE month = '2026-01';

-- Count actual writes, including trigger effects. The one additional change
-- is this watermark insert. All three attempted loads must leave it unchanged.
INSERT INTO watermark SELECT total_changes() + 1;
INSERT INTO load_batch VALUES ('2026-01', 4, '2026-04-10', 3194);
INSERT INTO load_batch VALUES ('2026-01', 3, '2026-03-11', 3200);
INSERT INTO checks SELECT 'Incomplete and conflicting batches make zero writes',
  total_changes() = expected_changes FROM watermark;

UPDATE incoming_trip SET pickup_local = '2026-02-01 00:10:00', fare_cents = 2200
  WHERE fare_cents = 2000;
UPDATE watermark SET expected_changes = total_changes() + 1;
INSERT INTO load_batch VALUES ('2026-01', 3, '2026-04-10', 3194);
INSERT INTO checks SELECT 'February pickup blocks the entire January batch',
  total_changes() = expected_changes FROM watermark;

SELECT 'PASS', test FROM checks;
SELECT month, COUNT(*) AS rides, SUM(fare_cents) / 100.0 AS fares_usd FROM trip GROUP BY month;
SELECT month, released, index_tenths / 10.0 AS cpi_value FROM cpi ORDER BY month, released;
