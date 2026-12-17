## Lab 1.1 — top 5 merchant theo net (tuần 01-07/11)
- Công cụ / model: Claude Code / Claude Opus 5.5
- Prompt: `python -m finrecon prompts render sql.generate "question=Top 5 merchant theo doanh thu thuần tuần 01-07/11"`
- Output AI (rút gọn):
  ```sql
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
  ```
  Giả định: năm 2026; tuần = 01→07/11 theo business_date (giờ VN), tính cả hai đầu; dùng net_vnd có sẵn trong mart.
- Tôi đã sửa gì và vì sao: tôi điền thêm cột success vì AI nhầm cột 
- Bằng chứng đúng: pytest -k q02 PASS; top 1 = M015 net 223,010,528
- Thời gian: tự làm ~?' / với AI ~?'

## Lab 1.2 — success rate by channel
- Công cụ / model: Claude Code / Claude Opus 5.5
- Prompt: `python -m finrecon prompts render sql.generate "question=Với mỗi channel: tổng giao dịch, số thành công, tỷ lệ thành công (4 chữ số), sắp xếp giảm dần."`
- Output AI (rút gọn):
  ```sql
  SELECT 
    channel, 
    COUNT(*) AS txn_count,
    SUM(CASE WHEN status = 'SUCCESS' THEN 1 ELSE 0 END) AS success_count,
    ROUND(1.0 * SUM(CASE WHEN status = 'SUCCESS' THEN 1 ELSE 0 END) / COUNT(*), 4) AS success_rate
  FROM stg_transactions GROUP BY channel ORDER BY success_rate DESC;
  ```
  Giả định: sắp xếp theo success_rate; mẫu số = mọi trạng thái; không lọc ngày.
- Tôi đã sửa gì và vì sao: (điền) — test yêu cầu tên cột `total_txn`, `success_txn` (AI đặt `txn_count`, `success_count`).
- Bằng chứng đúng: pytest -k q03 FAIL (sai tên cột); tổng txn_count = 2782 (= số dòng stg_transactions)
- Thời gian: tự làm ~?' / với AI ~?'

## Lab 1.3 — tóm tắt đối soát theo result
- Công cụ / model: Claude Code / Claude Opus 5.5
- Prompt: `python -m finrecon prompts render sql.generate "question=Theo từng result: số giao dịch, tổng tiền gateway, tổng tiền ngân hàng, tổng chênh lệch."`
- Output AI (rút gọn):
  ```sql
  SELECT result, COUNT(*) AS txn_count,
         COALESCE(SUM(gateway_amount_vnd), 0) AS gateway_amount_vnd,
         COALESCE(SUM(bank_amount_vnd), 0) AS bank_amount_vnd,
         COALESCE(SUM(diff_vnd), 0) AS diff_vnd
  FROM mart_reconciliation GROUP BY result ORDER BY txn_count DESC;
  ```
  Giả định: diff_vnd = gateway − bank (lấy từ mart); NULL coi như 0; tổng có dấu.
- Tôi đã sửa gì và vì sao: (điền) — test yêu cầu cột `n_txn`; file q04 còn dòng `SELECT 'TODO' AS todo;` phải xoá.
- Bằng chứng đúng: pytest -k q04 FAIL (2 lỗi trên); số dòng: MATCHED 2377, MISSING_IN_BANK 12, AMOUNT_MISMATCH 8, ORPHAN_IN_BANK 5 (tổng 2402)
- Thời gian: tự làm ~?' / với AI ~?'
