"""Chạy golden set cho SQL Agent (Lab 3.4): python evals/run_golden.py

So tập kết quả (multiset các dòng, bỏ qua tên/thứ tự cột và thứ tự dòng), không so chữ SQL.
Model chọn bằng biến môi trường FINRECON_LLM / LLM_MODEL (mặc định mock).
"""
from __future__ import annotations

import sys
import time
from collections import Counter
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finrecon.agents.guard import run_readonly  # noqa: E402
from finrecon.agents.sql_agent import ask  # noqa: E402
from finrecon.config import PATHS  # noqa: E402


def as_set(rows: list[dict]) -> Counter:
    def norm(v):
        return round(v, 2) if isinstance(v, float) else v
    return Counter(tuple(sorted((norm(v) for v in r.values()), key=repr)) for r in rows)


def main() -> int:
    cases = yaml.safe_load((Path(__file__).parent / "golden_sql.yaml").read_text(encoding="utf-8"))
    results = []
    for c in cases:
        t0 = time.perf_counter()
        try:
            r = ask(c["question"])
        except Exception as e:  # vd mock chưa có câu trả lời mẫu, model không gọi được
            r = {"status": "ERROR", "trace": [], "message": str(e)}
        secs = time.perf_counter() - t0
        if r["status"] != c["expect_status"]:
            ok = False
        elif r["status"] == "OK":
            ref = run_readonly(PATHS.warehouse, c["reference_sql"], max_rows=1000)["rows"]
            ok = as_set(r["rows"]) == as_set(ref)
        else:
            ok = True
        results.append((c["id"], c["level"], ok, len(r["trace"]), r["status"], secs, r.get("message", "")))

    print(f"{'id':<28} {'loại':<7} {'đạt':<5} {'bước':>4}  {'trạng thái':<15} {'giây':>5}  ghi chú")
    print("-" * 100)
    for cid, level, ok, steps, status, secs, msg in results:
        print(f"{cid:<28} {level:<7} {'PASS' if ok else 'FAIL':<5} {steps:>4}  {status:<15} {secs:>5.2f}  {msg[:40]}")
    passed = sum(r[2] for r in results)
    steps = [r[3] for r in results if r[3]]
    print("-" * 100)
    print(f"Đạt {passed}/{len(results)}; số bước trung bình {sum(steps) / max(len(steps), 1):.2f}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
