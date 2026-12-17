-- Business question: Tăng trưởng GMV tuần sau so với tuần trước theo ngành hàng.
-- Tuần 1 = 01-07/11, tuần 2 = 08-14/11. Kỹ thuật: LAG().
-- TODO (Buổi 1): viết SQL bằng prompt sql.generate (P1.2), rồi review (P1.3).
WITH weekly AS (
    SELECT category,
           CASE WHEN business_date <= '2026-11-07' THEN 1 ELSE 2 END AS week,
           SUM(gross_vnd) AS gmv_vnd
    FROM mart_daily_merchant_revenue
    WHERE business_date BETWEEN '2026-11-01' AND '2026-11-14'
    GROUP BY category, week
), wow AS (
    SELECT category, week, gmv_vnd,
           LAG(gmv_vnd) OVER (PARTITION BY category ORDER BY week) AS prev_gmv_vnd
    FROM weekly
)
SELECT category, prev_gmv_vnd AS gmv_w1, gmv_vnd AS gmv_w2,
       ROUND(100.0 * (gmv_vnd - prev_gmv_vnd) / prev_gmv_vnd, 2) AS wow_pct
FROM wow
WHERE week = 2
ORDER BY wow_pct DESC;
