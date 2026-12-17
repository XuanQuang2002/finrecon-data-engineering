-- Business question: Top 3 khách hàng chi tiêu nhiều nhất trong từng phân khúc (segment).
-- Kỹ thuật: CTE + window function RANK() OVER (PARTITION BY ...).
-- Không lấy cột PII (full_name, phone).
-- TODO (Buổi 1): viết SQL bằng prompt sql.generate (P1.2), rồi review (P1.3).
WITH spend AS (
    SELECT c.segment, t.customer_id, COUNT(*) AS success_txn, SUM(t.amount_vnd) AS total_spend_vnd
    FROM stg_transactions t
    JOIN dim_customers c ON c.customer_id = t.customer_id
    WHERE t.status = 'SUCCESS'
    GROUP BY c.segment, t.customer_id
), ranked AS (
    SELECT segment, customer_id, success_txn, total_spend_vnd,
           RANK() OVER (PARTITION BY segment ORDER BY total_spend_vnd DESC) AS rnk
    FROM spend
)
SELECT segment, customer_id, success_txn, total_spend_vnd, rnk
FROM ranked
WHERE rnk <= 3
ORDER BY segment, rnk, customer_id;
