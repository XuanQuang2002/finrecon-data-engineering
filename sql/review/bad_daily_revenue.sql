-- Query do một bạn junior viết (hoặc AI sinh lần đầu). Dùng để luyện "AI Explain & Review".
-- Yêu cầu nghiệp vụ: doanh thu thuần theo ngày (giờ Việt Nam) của các merchant ACTIVE.
-- SELECT substr(t.txn_time_utc, 1, 10) AS day,
--        SUM(t.amount_vnd) - SUM(t.amount_vnd * m.fee_rate_bps / 10000.0) AS net_revenue
-- FROM stg_transactions t, dim_merchants m
-- WHERE t.merchant_id = m.merchant_id
--   AND m.status = 'ACTIVE'
-- GROUP BY day
-- ORDER BY day;

-- Lỗi 1: Sử dụng dấu phẩy trong FROM thay vì JOIN, có thể gây ra lỗi nếu không có điều kiện join đúng.
-- Lỗi 2: Không sử dụng JOIN rõ ràng, nên khó đọc và dễ gây nhầm lẫn.
-- Lỗi 3: Không xử lý trường hợp t.amount_vnd hoặc m.fee_rate_bps có thể là NULL, dẫn đến kết quả SUM có thể bị NULL.

SELECT t.business_date AS day,
       SUM(t.amount_vnd) - SUM(t.amount_vnd * m.fee_rate_bps / 10000) AS net_revenue
FROM stg_transactions t
JOIN dim_merchants m ON m.merchant_id = t.merchant_id
WHERE m.status = 'ACTIVE'
  AND t.status = 'SUCCESS'
GROUP BY t.business_date
ORDER BY t.business_date;