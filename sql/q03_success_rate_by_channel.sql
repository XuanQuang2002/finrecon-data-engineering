-- Business question: Tỷ lệ giao dịch thành công theo kênh thanh toán.
-- Grain: 1 dòng / channel. Mẫu số = mọi trạng thái (kể cả PENDING).
-- TODO (Buổi 1): viết SQL bằng prompt sql.generate (P1.2), rồi review (P1.3).
SELECT 
    channel, 
    COUNT(*) AS txn_count, 
    SUM(CASE WHEN status = 'SUCCESS' THEN 1 ELSE 0 END) AS success_count, 
    ROUND(1.0 * SUM(CASE WHEN status = 'SUCCESS' THEN 1 ELSE 0 END) / COUNT(*), 4) AS success_rate 
FROM stg_transactions 
GROUP BY channel 
ORDER BY success_rate DESC;
