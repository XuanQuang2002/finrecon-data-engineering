"""Transform: làm sạch, chuẩn hoá, đối soát và tổng hợp doanh thu.

Nguyên tắc (được dùng làm "contract" khi nhờ AI sinh / review code ở Buổi 2):
- Tiền là số nguyên VND (không dùng float).
- Thời gian lưu UTC; ngày nghiệp vụ (business_date) theo giờ Việt Nam (UTC+7).
- Bản ghi lỗi KHÔNG bị xoá âm thầm: đưa vào bảng quarantine kèm reason.
- Hàm thuần (pure function): nhận DataFrame, trả DataFrame -> dễ test.
"""
from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd

from ..config import VN_TZ

VALID_STATUS = {"SUCCESS", "FAILED", "REFUNDED", "PENDING"}
VALID_CHANNEL = {"QR", "CARD", "WALLET", "BANK_TRANSFER"}


def _parse_utc(value: str) -> datetime | None:
    """Chỉ chấp nhận timestamp có múi giờ; trả None nếu thiếu/sai."""
    try:
        ts = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None
    if ts.tzinfo is None:
        return None
    return ts


def _reject_reason(row: pd.Series) -> str | None:
    if not row["txn_id"]:
        return "missing_txn_id"
    if not row["merchant_id"]:
        return "missing_merchant_id"
    if not row["amount_vnd"].lstrip("-").isdecimal():   # "99.5", "1,250,000" fail
        return "amount_not_integer"
    if int(row["amount_vnd"]) <= 0:
        return "amount_not_positive"
    if row["currency"] != "VND":
        return "unsupported_currency"
    if row["status"] not in VALID_STATUS:
        return "invalid_status"
    if row["channel"] not in VALID_CHANNEL:
        return "invalid_channel"
    if _parse_utc(row["txn_time"]) is None:
        return "timezone_missing_or_invalid"
    return None


def clean_transactions(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Trả về (clean, quarantine, stats)."""
    df = raw.apply(lambda s: s.str.strip())
    before = len(df)
    df = df.drop_duplicates()                      # 1) bỏ bản ghi trùng hoàn toàn
    exact_dups = before - len(df)

    reasons = df.apply(_reject_reason, axis=1)     # 2) validate từng dòng
    quarantine = df[reasons.notna()].assign(reason=reasons[reasons.notna()])
    good = df[reasons.isna()].copy()

    conflict = good["txn_id"].duplicated(keep=False)  # 3) cùng txn_id nhưng khác nội dung
    quarantine = pd.concat([quarantine, good[conflict].assign(reason="conflicting_duplicate")])
    good = good[~conflict]

    ts = good["txn_time"].map(_parse_utc)
    good["txn_time_utc"] = ts.map(lambda t: t.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"))
    good["business_date"] = ts.map(lambda t: t.astimezone(VN_TZ).date().isoformat())
    good["amount_vnd"] = good["amount_vnd"].astype("int64")
    clean = good[["txn_id", "merchant_id", "customer_id", "txn_time_utc", "business_date",
                  "amount_vnd", "channel", "status"]].sort_values("txn_id").reset_index(drop=True)
    stats = {"input_rows": before, "exact_duplicates": exact_dups, "clean_rows": len(clean),
             "quarantined": len(quarantine),
             "quarantine_by_reason": quarantine["reason"].value_counts().sort_index().to_dict()}
    return clean, quarantine.reset_index(drop=True), stats


def clean_settlements(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.apply(lambda s: s.str.strip()).drop_duplicates()
    df["settled_amount_vnd"] = df["settled_amount_vnd"].astype("int64")
    df["fee_vnd"] = df["fee_vnd"].astype("int64")
    return df.sort_values("bank_ref").reset_index(drop=True)


def reconcile(tx: pd.DataFrame, st: pd.DataFrame) -> pd.DataFrame:
    """Đối soát giao dịch SUCCESS của gateway với file settlement của ngân hàng.

    Kết quả: MATCHED | AMOUNT_MISMATCH | MISSING_IN_BANK | ORPHAN_IN_BANK.
    Dùng FULL OUTER JOIN để không bỏ sót phía nào.
    """
    gw = tx[tx["status"] == "SUCCESS"][["txn_id", "merchant_id", "business_date", "amount_vnd"]]
    bank = st[["txn_id", "bank_ref", "settle_date", "settled_amount_vnd"]]
    df = gw.merge(bank, on="txn_id", how="outer", indicator=True).rename(
        columns={"amount_vnd": "gateway_amount_vnd", "settled_amount_vnd": "bank_amount_vnd"})
    df["gateway_amount_vnd"] = df["gateway_amount_vnd"].astype("Int64")
    df["bank_amount_vnd"] = df["bank_amount_vnd"].astype("Int64")
    df["diff_vnd"] = df["gateway_amount_vnd"].fillna(0) - df["bank_amount_vnd"].fillna(0)
    df["result"] = "MATCHED"
    df.loc[df["diff_vnd"] != 0, "result"] = "AMOUNT_MISMATCH"
    df.loc[df["_merge"] == "left_only", "result"] = "MISSING_IN_BANK"
    df.loc[df["_merge"] == "right_only", "result"] = "ORPHAN_IN_BANK"
    return df.drop(columns="_merge").sort_values("txn_id").reset_index(drop=True)


def daily_merchant_revenue(tx: pd.DataFrame, merchants: pd.DataFrame) -> pd.DataFrame:
    """Doanh thu theo (business_date, merchant). Grain: 1 dòng / ngày / merchant."""
    df = tx.merge(merchants[["merchant_id", "category", "fee_rate_bps"]], on="merchant_id", how="left")
    df["is_success"] = (df["status"] == "SUCCESS").astype("int64")
    df["gross"] = df["amount_vnd"] * df["is_success"]
    df["fee"] = df["gross"] * df["fee_rate_bps"] // 10_000
    out = df.groupby(["business_date", "merchant_id", "category"], as_index=False, dropna=False).agg(
        txn_count=("txn_id", "count"), success_count=("is_success", "sum"),
        gross_vnd=("gross", "sum"), fee_vnd=("fee", "sum"))
    out["net_vnd"] = out["gross_vnd"] - out["fee_vnd"]
    out["success_rate"] = (out["success_count"] / out["txn_count"]).round(4)
    return out
