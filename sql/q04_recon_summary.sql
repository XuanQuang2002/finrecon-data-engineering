-- Business question: Tóm tắt kết quả đối soát gateway vs ngân hàng.
-- Grain: 1 dòng / result. diff_vnd = gateway - bank (NULL coi như 0).
-- TODO (Buổi 1): viết SQL bằng prompt sql.generate (P1.2), rồi review (P1.3).
SELECT 'TODO' AS todo;
SELECT 
    result, 
    COUNT(*) AS txn_count, 
    COALESCE(SUM(gateway_amount_vnd), 0) AS gateway_amount_vnd, 
    COALESCE(SUM(bank_amount_vnd), 0) AS bank_amount_vnd, 
    COALESCE(SUM(diff_vnd), 0) AS diff_vnd 
FROM mart_reconciliation 
GROUP BY result 
ORDER BY txn_count DESC;