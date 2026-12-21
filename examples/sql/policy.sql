-- Policy analytics | Control join cardinality before summing premiums
-- Run with: sqlite3 -bail :memory: < policy.sql
-- Independent example with invented records, whole dollars and temporary tables.
-- Each policy belongs to one source. Claims inherit the originating policy source.
-- The fixture covers a single period with one row per policy in its source.

CREATE TEMP TABLE policy (
  source TEXT NOT NULL,
  policy_id INTEGER NOT NULL,
  premium INTEGER NOT NULL,
  PRIMARY KEY (source, policy_id)
);
CREATE TEMP TABLE claim (
  claim_id INTEGER PRIMARY KEY,
  source TEXT NOT NULL,
  policy_id INTEGER NOT NULL,
  paid INTEGER NOT NULL,
  FOREIGN KEY (source, policy_id) REFERENCES policy(source, policy_id)
);
PRAGMA foreign_keys = ON;
INSERT INTO policy VALUES ('A',101,800), ('A',102,500), ('B',101,500);
INSERT INTO claim VALUES (1,'A',101,200), (2,'A',101,175), (3,'B',101,125);

-- Even with the right composite key, two claims repeat A-101's premium.
CREATE TEMP VIEW direct_join AS
SELECT p.source, p.policy_id, p.premium, COALESCE(c.paid,0) AS paid
FROM policy AS p LEFT JOIN claim AS c USING (source, policy_id);

-- Aggregate the many side to one row per policy before joining.
CREATE TEMP VIEW policy_totals AS
WITH claims_by_policy AS (
  SELECT source, policy_id, SUM(paid) AS paid
  FROM claim
  GROUP BY source, policy_id
)
SELECT p.source, p.policy_id, p.premium, COALESCE(c.paid,0) AS paid
FROM policy AS p LEFT JOIN claims_by_policy AS c USING (source, policy_id);

SELECT 'Direct join', * FROM direct_join ORDER BY source, policy_id, paid DESC;
SELECT 'Grouped join', * FROM policy_totals ORDER BY source, policy_id;
SELECT 'Strategy', 'Rows', 'Premium', 'Claims paid'
UNION ALL SELECT 'Direct', COUNT(*), SUM(premium), SUM(paid) FROM direct_join
UNION ALL SELECT 'Grouped', COUNT(*), SUM(premium), SUM(paid) FROM policy_totals;

-- Make every important invariant testable. A zero or NULL fails a constraint.
CREATE TEMP TABLE checks (
  test TEXT PRIMARY KEY,
  passed INTEGER NOT NULL CHECK (passed = 1)
);
INSERT INTO checks SELECT 'Direct join repeats the $800 premium',
  COUNT(*) = 4 AND SUM(premium) = 2600 AND SUM(paid) = 500 FROM direct_join;
INSERT INTO checks SELECT 'DISTINCT loses a separate $500 policy',
  SUM(DISTINCT premium) = 1300 FROM direct_join;
INSERT INTO checks SELECT 'One row per source and policy',
  COUNT(*) = (SELECT COUNT(*) FROM policy)
  AND NOT EXISTS (SELECT 1 FROM policy_totals GROUP BY source, policy_id HAVING COUNT(*) > 1)
  FROM policy_totals;
INSERT INTO checks SELECT 'Both original totals reconcile',
  SUM(premium) = (SELECT SUM(premium) FROM policy)
  AND SUM(paid) = (SELECT SUM(paid) FROM claim)
  FROM policy_totals;
INSERT INTO checks SELECT 'Both 101 policies stay distinct',
  SUM(source = 'A' AND policy_id = 101 AND paid = 375) = 1
  AND SUM(source = 'B' AND policy_id = 101 AND paid = 125) = 1 FROM policy_totals;
INSERT INTO checks SELECT 'Unclaimed policy is retained',
  COUNT(*) = 1 FROM policy_totals WHERE source = 'A' AND policy_id = 102 AND paid = 0;
SELECT 'PASS',test FROM checks;
