# DQ_REPORT — Buổi 5: chất lượng dữ liệu FinRecon

- **Dữ liệu:** giao dịch 01–14/11/2026, file quyết toán đến 15/11/2026.
- **Bộ rule:** 19 rule trong `quality_rules/staging.yaml`. Chạy ngày 31/12/2026.

## 1. Scorecard theo chiều chất lượng

Nguồn: `python -m finrecon dq`.

| Chiều | Số rule | Số đạt | Rule |
|---|---|---|---|
| Completeness | 3 | 3 | `tx_id_not_null`, `st_txn_not_null`, `st_customer_null_pct` |
| Validity | 7 | 7 | `tx_amount_positive`, `tx_status_accepted`, `tx_id_format`, `st_amount_positive`, `st_settle_date_format`, `st_fee_non_negative`, `recon_result_accepted` |
| Uniqueness | 4 | 4 | `tx_id_unique`, `st_txn_unique`, `st_bank_ref_unique`, `recon_txn_unique` |
| Consistency | 3 | 3 | `tx_merchant_fk`, `st_fee_max_2pct`, `recon_matched_zero_diff` |
| Volume | 2 | 2 | `tx_daily_volume`, `st_daily_volume` |
| **Tổng** | **19** | **19** | **Score 100.0** |

Score 100 nghĩa là dữ liệu đạt mọi rule, không có nghĩa là gateway và ngân hàng đã khớp hoàn toàn. Các giao dịch lệch nằm ở mục 3.

## 2. Trước và sau drill `duplicate_resend`

Tình huống: ngân hàng gửi lại 40 dòng quyết toán với `bank_ref` mới, trùng `txn_id`.
Nguồn: `python -m finrecon run` và `python -m finrecon drill duplicate_resend`.

| Chỉ số | Trước drill | Sau drill |
|---|---|---|
| Score | 100.0 | 89.5 |
| Rule đạt | 19/19 | 17/19 |
| Uniqueness | 4/4 | 2/4 |
| Rule không đạt | Không có | `st_txn_unique`, `recon_txn_unique` (mỗi rule 80 dòng) |
| Pipeline | SUCCESS | FAILED: `QualityGateError` |
| Publish | Có | Không |

- **Vì sao 80 dòng:** 40 giao dịch bị trùng, mỗi giao dịch đếm cả bản gốc và bản gửi lại.
- **Nếu không có quality gate:** khi chạy thử với gate tắt, số giao dịch MATCHED tăng từ 2.377 lên 2.417, và số tiền MATCHED bị tính thừa 42.837.000 đồng (`q04_recon_summary`). Chênh lệch của nhóm này vẫn bằng 0, nên nhìn báo cáo sẽ không thấy lỗi.
- **`st_bank_ref_unique` vẫn đạt** vì các dòng gửi lại có mã mới. Cần kiểm tra trùng theo `txn_id`, không chỉ theo mã ngân hàng.

## 3. Báo cáo cho Trưởng phòng Tài chính

1. Từ 01 đến 14/11/2026, cổng thanh toán ghi nhận 2.402.872.000 đồng giao dịch thành công [`q01_daily_gmv`].
2. Có 2.377 giao dịch, trị giá 2.388.158.000 đồng, đã khớp hoàn toàn với ngân hàng [`q04_recon_summary`].
3. Có 12 giao dịch, trị giá 11.004.000 đồng, chưa xuất hiện trong file quyết toán của ngân hàng; lớn nhất là TX0000794 với 3.884.000 đồng [`q04_recon_summary`, `q05_mismatch_detail`].
4. Ngoài ra, 8 giao dịch bị ngân hàng ghi thấp hơn tổng cộng 25.000 đồng, và 5 khoản trị giá 2.500.000 đồng có ở ngân hàng nhưng không có ở cổng thanh toán [`q04_recon_summary`].
5. Đề nghị Tài chính gửi ngân hàng danh sách 25 giao dịch này để tra soát, ưu tiên 12 giao dịch chưa thấy quyết toán [`q05_mismatch_detail`].

Các query nằm trong thư mục `sql/`. Chạy lại bằng `python -m finrecon sql sql/<tên query>.sql`.

## 4. Bảng mutation

Test: `tests/test_b05_generated.py`. Mỗi đột biến sửa một chỗ trong `finrecon/etl/transform.py`.

| Test | Đột biến | Test fail? |
|---|---|---|
| `test_business_date_uses_vietnam_time` | bỏ `astimezone(VN_TZ)` | có |
| `test_zero_amount_is_quarantined` | `<= 0` → `< 0` | có |
| `test_conflicting_duplicates_are_all_quarantined` | `keep=False` → `keep="first"` | có |
| `test_no_input_row_is_lost` | bỏ `drop_duplicates()` | có |
| `test_bank_only_row_is_orphan` | `"outer"` → `"left"` | có |
| `test_gateway_only_row_is_missing_in_bank` | `"outer"` → `"right"` | có |
| `test_bank_paying_more_is_a_mismatch` | `diff_vnd != 0` → `diff_vnd > 0` | có |
| `test_only_success_transactions_are_reconciled` | bỏ điều kiện `status == "SUCCESS"` | có |
| `test_fee_is_floored_per_transaction` | `// 10_000` → `/ 10_000` | có |
| `test_failed_transaction_counts_but_earns_nothing` | bỏ `* is_success` khi tính `gross` | có |

Mỗi đột biến chỉ làm fail đúng test tương ứng. Với code gốc, cả 10 test đều đạt.
