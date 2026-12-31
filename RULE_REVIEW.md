# RULE_REVIEW — Buổi 4: rule do Validation Agent đề xuất

- **Nguồn:** `python -m finrecon suggest-rules` trên `data/raw/transactions.csv` (2.800 dòng), LLM ở chế độ mock.
- **Kết quả agent:** 10 rule đề xuất, 9 hợp lệ, 1 bị loại.
- **Số dòng vi phạm:** rule engine là bài Buổi 5 nên agent hiện ghi "chưa dry-run". Các số dưới đây được đếm riêng bằng pandas; cần chạy lại `suggest-rules` sau Lab 5.1 để đối chiếu.

## Quyết định

| Rule | Mức | Dòng vi phạm | Quyết định | Lý do |
|---|---|---|---|---|
| `raw_tx_id_not_null` | error | 0 | Nhận | `txn_id` là khoá đối soát với ngân hàng, không được trống. |
| `raw_tx_id_unique` | error | 12 | Nhận | Mã trùng có thể nhân đôi doanh thu. |
| `raw_merchant_not_null` | error | 4 | Nhận | Thiếu merchant thì không tính được phí và doanh thu thuần. |
| `raw_amount_positive` | error | 3 | Nhận | Số tiền phải dương; trần 500 triệu trùng với rule `tx_amount_positive` đang áp dụng. |
| `raw_status_accepted` | error | 2 | Nhận | Bắt được `SUCESS` (sai chính tả từ nguồn). Báo đội nguồn sửa, không thêm giá trị sai vào danh sách. |
| `raw_time_has_timezone` | error | 3 | Nhận | Thiếu múi giờ thì không xác định được `business_date`. |
| `raw_currency_vnd` | warn | 0 | Nhận | Giữ mức `warn`, xem thảo luận bên dưới. |
| `raw_merchant_format` | warn | 4 | **Sửa** | Đổi `M\d{3}` thành `M\d{3,}`. Cả 4 dòng vi phạm là mã trống, đã có `raw_merchant_not_null` bắt. |
| `raw_payment_method_not_null` | warn | Không chạy được | **Từ chối** | Cột `payment_method` không tồn tại, do AI bịa. Nguồn chỉ có cột `channel`. |
| `raw_amount_is_money` | error | Không chạy được | **Từ chối** | Check `is_currency` không được hỗ trợ; agent đã tự loại. `raw_amount_positive` đã kiểm tra cột này. |

Tổng: nhận 7, sửa 1, từ chối 2.

## Thảo luận

**Regex `M\d{3}` có bền vững không?** Không. Rule engine cần khớp toàn bộ chuỗi, nên merchant thứ 1000 (`M1000`) sẽ bị báo sai dù hợp lệ. `M\d{3,}` chấp nhận từ 3 chữ số trở lên. Muốn biết merchant có thật hay không thì dùng `foreign_key` tới `dim_merchants` (rule `tx_merchant_fk` đang làm việc này).

**Rule currency mức `warn` hay `error`?** Chọn `warn`. `clean_transactions()` đã đưa giao dịch khác VND vào quarantine với lý do `unsupported_currency`, nên chúng không lọt vào tổng tiền. Mức `error` sẽ chặn báo cáo cả ngày chỉ vì một dòng đã được cách ly. Nên nâng lên `error` nếu sau này bỏ bước cách ly đó.

## Trước khi kích hoạt

1. **Không chép thẳng vào `quality_rules/staging.yaml`.** Các rule này nhắm tới bảng nguồn `transactions`, còn quality gate chỉ nhận các bảng đã xử lý (`stg_transactions`, `stg_settlements`...). Cần một bước kiểm tra riêng cho dữ liệu nguồn.
2. **Chưa dùng mức `error` để chặn pipeline ở lớp nguồn.** Năm rule mức `error` đang có vi phạm, nên sẽ chặn mọi lần chạy trên dữ liệu hiện tại dù pipeline đã loại trùng và cách ly dòng lỗi. Ở lớp nguồn, dùng chúng để cảnh báo.
3. **Yêu cầu `activate_rules` hiện chứa cả 9 rule**, gồm rule cần sửa và rule bị từ chối. Reject yêu cầu đó, rồi đưa 8 rule đã chốt vào qua Pull Request.

# RULE_REVIEW — Buổi 5: rule cho settlement và đối soát

- **Nguồn:** AI đề xuất từ `python -m finrecon profile settlements` (2.390 dòng) và cấu trúc bảng `mart_reconciliation` (2.402 dòng). Danh sách đầy đủ: `quality_rules/suggested/settlements.yaml`.
- **Bối cảnh nghiệp vụ:** mỗi `txn_id` chỉ quyết toán một lần; `fee_vnd` ≤ 2% số tiền.
- **Dry-run:** chạy bằng rule engine trên `stg_settlements` và `mart_reconciliation`, ngày 31/12/2026.

## Quyết định

| Rule | Đề xuất của AI | Quyết định | Lý do | Dry-run |
|---|---|---|---|---|
| `st_bank_ref_unique` | `bank_ref` không trùng (error) | Nhận | Mỗi dòng quyết toán có một mã tham chiếu riêng. | 0 vi phạm |
| `st_settle_date_format` | `settle_date` dạng YYYY-MM-DD (error) | Nhận | Sai định dạng thì không so được ngày quyết toán. Rule chỉ kiểm tra dạng chuỗi, không bắt được ngày không tồn tại như `2026-13-45`. | 0 vi phạm |
| `st_fee_non_negative` | `fee_vnd` ≥ 0 (error) | Nhận | Phí âm làm sai số tiền thực nhận. | 0 vi phạm |
| `st_daily_volume` | 1.000–100.000 dòng (warn) | Nhận | Phát hiện file thiếu nhiều hoặc bị nhân bản. Chỉ cảnh báo vì khối lượng có thể thay đổi hợp lệ. | rows=2390, đạt |
| `recon_txn_unique` | `txn_id` không trùng (error) | Nhận | Một dòng cho mỗi giao dịch; trùng sẽ làm sai tổng đối soát. | 0 vi phạm |
| `recon_result_accepted` | `result` thuộc 4 giá trị (error) | Nhận | Báo cáo đối soát chỉ định nghĩa 4 kết quả này. | 0 vi phạm |
| `st_bank_ref_format` | `bank_ref` khớp `BR[0-9]{8}` (warn) | **Từ chối** | 5 dòng vi phạm có mã `BRX...`, đều đã được đối soát báo là `ORPHAN_IN_BANK`. | 5 vi phạm |
| `st_txn_fk` | `txn_id` có trong `stg_transactions` (warn) | **Từ chối** | Vi phạm đúng 5 dòng trên. Tìm giao dịch lệch hai phía là việc của bước đối soát. | 5 vi phạm |
| `st_settle_freshness` | `settle_date` cách hôm nay ≤ 2 ngày (warn) | **Từ chối** | Dữ liệu lab cố định ở tháng 11/2026 và pipeline không truyền `today`, nên rule luôn báo sai. Xem lại khi có dữ liệu hằng ngày. | latest=2026-11-15, lag_days=46 |

Tổng: nhận 6, từ chối 3.

## Sau khi kích hoạt

- 6 rule được nhận đã có trong `quality_rules/staging.yaml`. Sau khi thêm 2 rule `custom_sql` ở Lab 5.5, tổng là 19 rule. Chạy lại pipeline: score 100.0, 0 error, 0 warning.
- Drill `duplicate_resend` bị chặn bởi 2 rule: `st_txn_unique` và `recon_txn_unique`, mỗi rule 80 dòng vi phạm (40 giao dịch gửi lại, đếm cả bản gốc và bản gửi lại).
- **Bổ sung ở Lab 5.5:** `st_fee_max_2pct` (phí ≤ 2%) và `recon_matched_zero_diff` (`MATCHED` có `diff_vnd = 0`), dùng check `custom_sql`, mức error. Dry-run: 0 vi phạm.
