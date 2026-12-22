"""Load: ghi warehouse SQLite theo kiểu atomic (build file tạm rồi thay thế).

Nếu pipeline lỗi giữa chừng, warehouse cũ vẫn nguyên vẹn -> người dùng
dashboard không bao giờ thấy dữ liệu "nửa cũ nửa mới".
"""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path

import pandas as pd


def load_tables(db_path: Path, tables: dict[str, pd.DataFrame]) -> dict[str, int]:
    db_path = Path(db_path)
    tmp = db_path.with_name(db_path.name + ".building")
    tmp.unlink(missing_ok=True)
    con = sqlite3.connect(tmp)
    try:
        for name, df in tables.items():
            df.to_sql(name, con, index=False)
        con.commit()
    finally:
        con.close()
    os.replace(tmp, db_path)
    return {name: len(df) for name, df in tables.items()}


def query(db_path: Path, sql: str, params: tuple = ()) -> list[dict]:
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in con.execute(sql, params).fetchall()]
    finally:
        con.close()
