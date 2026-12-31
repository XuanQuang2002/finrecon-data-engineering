"""Buổi 5 (Lab 5.4) — test do AI hỗ trợ cho transform. Mọi giá trị expected đều được tính tay."""

import pandas as pd

from finrecon.etl.transform import clean_transactions, daily_merchant_revenue, reconcile


def raw_tx(**changes):
    return {
        "txn_id": "TX1",
        "merchant_id": "M1",
        "customer_id": "C1",
        "txn_time": "2026-11-01T03:00:00Z",
        "amount_vnd": "100000",
        "currency": "VND",
        "channel": "QR",
        "status": "SUCCESS",
        **changes,
    }


def gateway(*rows):
    df = pd.DataFrame(rows, columns=["txn_id", "amount_vnd", "status"])
    return df.assign(merchant_id="M1", business_date="2026-11-01")


def bank(*rows):
    df = pd.DataFrame(rows, columns=["txn_id", "settled_amount_vnd"])
    return df.assign(bank_ref="BR1", settle_date="2026-11-02")


MERCHANTS = pd.DataFrame({"merchant_id": ["M1"], "category": ["FOOD"], "fee_rate_bps": [120]})


# --- clean_transactions ---
def test_business_date_uses_vietnam_time():
    # 17:30 UTC ngày 1/11 = 00:30 ngày 2/11 giờ Việt Nam
    clean, _, _ = clean_transactions(pd.DataFrame([raw_tx(txn_time="2026-11-01T17:30:00Z")]))
    assert clean.loc[0, "business_date"] == "2026-11-02"


def test_zero_amount_is_quarantined():
    clean, quarantine, _ = clean_transactions(pd.DataFrame([raw_tx(), raw_tx(txn_id="TX2", amount_vnd="0")]))
    assert clean["txn_id"].tolist() == ["TX1"]
    assert quarantine["reason"].tolist() == ["amount_not_positive"]


def test_conflicting_duplicates_are_all_quarantined():
    # TX2 xuất hiện 2 lần với số tiền khác nhau: không biết bản nào đúng nên cách ly cả hai
    raw = pd.DataFrame([raw_tx(), raw_tx(txn_id="TX2"), raw_tx(txn_id="TX2", amount_vnd="200000")])
    clean, quarantine, _ = clean_transactions(raw)
    assert clean["txn_id"].tolist() == ["TX1"]
    assert quarantine["reason"].tolist() == ["conflicting_duplicate"] * 2


def test_no_input_row_is_lost():
    # Bất biến: 4 dòng vào = 1 dòng sạch + 2 dòng cách ly + 1 bản trùng hoàn toàn
    raw = pd.DataFrame(
        [raw_tx(), raw_tx(), raw_tx(txn_id="TX2", status="SUCESS"), raw_tx(txn_id="TX3", merchant_id="")]
    )
    clean, quarantine, stats = clean_transactions(raw)
    assert (len(clean), len(quarantine), stats["exact_duplicates"]) == (1, 2, 1)


# --- reconcile ---
def test_bank_only_row_is_orphan():
    r = reconcile(gateway(("TX1", 100_000, "SUCCESS")), bank(("TX1", 100_000), ("TX9", 500_000)))
    assert r["result"].tolist() == ["MATCHED", "ORPHAN_IN_BANK"]
    assert r["diff_vnd"].tolist() == [0, -500_000]


def test_gateway_only_row_is_missing_in_bank():
    r = reconcile(gateway(("TX1", 100_000, "SUCCESS"), ("TX2", 70_000, "SUCCESS")), bank(("TX1", 100_000)))
    assert r["result"].tolist() == ["MATCHED", "MISSING_IN_BANK"]
    assert r["diff_vnd"].tolist() == [0, 70_000]


def test_bank_paying_more_is_a_mismatch():
    # 100.000 - 101.000 = -1.000: lệch âm vẫn là lệch
    r = reconcile(gateway(("TX1", 100_000, "SUCCESS")), bank(("TX1", 101_000)))
    assert r["result"].tolist() == ["AMOUNT_MISMATCH"]
    assert r["diff_vnd"].tolist() == [-1_000]


def test_only_success_transactions_are_reconciled():
    tx = gateway(("TX1", 100_000, "SUCCESS"), ("TX2", 50_000, "FAILED"), ("TX3", 60_000, "REFUNDED"))
    assert reconcile(tx, bank(("TX1", 100_000)))["txn_id"].tolist() == ["TX1"]


# --- daily_merchant_revenue ---
def test_fee_is_floored_per_transaction():
    # 999 * 120 / 10.000 = 11,988 -> 11 mỗi giao dịch; 2 giao dịch = 22 (làm tròn sau khi cộng sẽ ra 23)
    r = daily_merchant_revenue(gateway(("TX1", 999, "SUCCESS"), ("TX2", 999, "SUCCESS")), MERCHANTS)
    assert r.loc[0, ["gross_vnd", "fee_vnd", "net_vnd"]].tolist() == [1998, 22, 1976]


def test_failed_transaction_counts_but_earns_nothing():
    # 1 thành công / 2 giao dịch = 0,5; chỉ 100.000 được tính doanh thu
    r = daily_merchant_revenue(gateway(("TX1", 100_000, "SUCCESS"), ("TX2", 50_000, "FAILED")), MERCHANTS)
    assert r.loc[0, ["txn_count", "success_count", "gross_vnd", "success_rate"]].tolist() == [2, 1, 100_000, 0.5]
