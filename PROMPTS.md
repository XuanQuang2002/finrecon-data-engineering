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

## Lab 1.5 — giao dịch cần tra soát (mismatch detail)
- Công cụ / model: Claude Code / Claude Opus 5.5
- Prompt: `python -m finrecon prompts render sql.generate "question=giao dịch cần tra soát, LEFT JOIN merchant, sắp theo |diff|."`
- Output AI (rút gọn):
  ```sql
  SELECT r.txn_id, r.result, r.merchant_id, m.merchant_name, r.business_date,
         r.gateway_amount_vnd, r.bank_ref, r.settle_date, r.bank_amount_vnd, r.diff_vnd
  FROM mart_reconciliation r
  LEFT JOIN dim_merchants m ON m.merchant_id = r.merchant_id
  WHERE r.result <> 'MATCHED'
  ORDER BY ABS(r.diff_vnd) DESC, r.txn_id;
  ```
  Giả định: "cần tra soát" = mọi result khác MATCHED; LEFT JOIN vì ORPHAN_IN_BANK không có merchant (INNER JOIN sẽ mất 5 dòng); sắp theo ABS(diff) để dòng âm (-500,000) không bị đẩy xuống cuối.
- Tôi đã sửa gì và vì sao: (điền)
- Bằng chứng đúng: pytest -k q05 PASS (2 passed); 25 dòng = 12 MISSING_IN_BANK + 8 AMOUNT_MISMATCH + 5 ORPHAN_IN_BANK, khớp Lab 1.3; top 1 = TX0000794 diff 3,884,000
- Thời gian: tự làm ~?' / với AI ~?'

## Lab 1.6 — top 3 khách hàng theo segment
- Công cụ / model: Claude Code / Claude Opus 5.5
- Prompt: `python -m finrecon prompts render sql.generate "question=top 3 khách/segment — RANK() OVER, không lấy PII."`
- Output AI (rút gọn):
  ```sql
  WITH spend AS (
    SELECT c.segment, t.customer_id, COUNT(*) AS success_txn, SUM(t.amount_vnd) AS total_spend_vnd
    FROM stg_transactions t JOIN dim_customers c ON c.customer_id = t.customer_id
    WHERE t.status = 'SUCCESS'
    GROUP BY c.segment, t.customer_id
  ), ranked AS (
    SELECT segment, customer_id, success_txn, total_spend_vnd,
           RANK() OVER (PARTITION BY segment ORDER BY total_spend_vnd DESC) AS rnk
    FROM spend
  )
  SELECT segment, customer_id, success_txn, total_spend_vnd, rnk
  FROM ranked WHERE rnk <= 3 ORDER BY segment, rnk, customer_id;
  ```
  Giả định: chi tiêu = SUM(amount_vnd) giao dịch SUCCESS; chỉ trả customer_id, không lấy full_name/phone [PII]; RANK() có thể ra >3 dòng/segment nếu bằng tiền (dữ liệu hiện không có); không lọc ngày.
- Tôi đã sửa gì và vì sao: (điền)
- Bằng chứng đúng: chạy read-only ra 9 dòng (3/segment: AFFLUENT, MASS, SME), top AFFLUENT = C0094 23,782,000; không có cột PII. pytest -k q06 PASS (2 passed).
- Thời gian: tự làm ~?' / với AI ~?'

## Lab 1.7 — GMV tuần 2 so tuần 1 theo ngành (WoW)
- Công cụ / model: Claude Code / Claude Opus 5.5
- Prompt: `python -m finrecon prompts render sql.generate "question=GMV tuần 2 so tuần 1 theo ngành — LAG()."`
- Output AI (rút gọn):
  ```sql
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
  FROM wow WHERE week = 2 ORDER BY wow_pct DESC;
  ```
  Giả định: GMV = gross_vnd (giao dịch SUCCESS) từ mart; tuần 1 = 01-07/11, tuần 2 = 08-14/11 theo business_date (giờ VN); category lấy từ mart; wow_pct = % tăng trưởng làm tròn 2 chữ số; nhân 100.0 để tránh chia số nguyên.
- Tôi đã sửa gì và vì sao: (điền)
- Bằng chứng đúng: chạy read-only ra 6 ngành, mỗi ngành 1 dòng: Education +8.76%, Gaming +6.67%, Travel +4.84%, F&B -5.01%, Utilities -5.01%, Retail -6.66%. pytest -k q07 PASS (2 passed, khớp pandas oracle).
- Thời gian: tự làm ~?' / với AI ~?'
