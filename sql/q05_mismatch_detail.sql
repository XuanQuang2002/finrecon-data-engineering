-- Business question: Danh sách giao dịch cần tra soát (mọi kết quả khác MATCHED),
-- ưu tiên chênh lệch tiền lớn nhất. Dùng LEFT JOIN vì ORPHAN_IN_BANK không có merchant.
-- TODO (Buổi 1): viết SQL bằng prompt sql.generate (P1.2), rồi review (P1.3).
SELECT 
    r.txn_id, 
    r.result, 
    r.merchant_id, 
    m.merchant_name, 
    r.business_date, 
    r.gateway_amount_vnd, 
    r.bank_ref, 
    r.settle_date, 
    r.bank_amount_vnd, 
    r.diff_vnd 
FROM mart_reconciliation r 
LEFT JOIN dim_merchants m ON m.merchant_id = r.merchant_id 
WHERE r.result <> 'MATCHED' 
ORDER BY ABS(r.diff_vnd) DESC, r.txn_id;
