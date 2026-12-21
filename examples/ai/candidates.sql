-- NULL source selects the portfolio. Set both parameters for one policy.
WITH selected AS (
    SELECT source, policy_id, premium
    FROM policy
    WHERE :source IS NULL OR (source = :source AND policy_id = :policy_id)
), detail AS (
    SELECT p.premium, c.paid
    FROM selected AS p LEFT JOIN claim AS c USING (source, policy_id)
), claims_by_policy AS (
    SELECT source, policy_id, SUM(paid) AS paid
    FROM claim
    GROUP BY source, policy_id
)
SELECT 'direct' AS candidate, SUM(premium) AS premium, COALESCE(SUM(paid), 0) AS paid
FROM detail
UNION ALL
SELECT 'distinct', SUM(DISTINCT premium), COALESCE(SUM(paid), 0)
FROM detail
UNION ALL
SELECT 'grouped', SUM(p.premium), COALESCE(SUM(c.paid), 0)
FROM selected AS p LEFT JOIN claims_by_policy AS c USING (source, policy_id);
