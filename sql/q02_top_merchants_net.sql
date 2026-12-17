-- Business question: Top 5 merchant theo doanh thu thuần (net) tuần 01-07/11/2026.
-- Grain: 1 dòng / merchant. Nguồn: mart đã tổng hợp sẵn (không tính lại từ stg).
-- TODO (Buổi 1): viết SQL bằng prompt sql.generate (P1.2), rồi review (P1.3).
SELECT 
    r.merchant_id, m.merchant_name,
    ROUND(r.success_rate * 100) AS success,
    -- SUM(r.gross_vnd) AS gross_vnd,
    -- SUM(r.fee_vnd) AS fee_vnd, 
    SUM(r.net_vnd) AS net_vnd
FROM mart_daily_merchant_revenue r 
JOIN dim_merchants m ON m.merchant_id = r.merchant_id 
WHERE r.business_date BETWEEN '2026-11-08' AND '2026-11-14' 
GROUP BY r.merchant_id, m.merchant_name 
ORDER BY net_vnd DESC 
LIMIT 5;