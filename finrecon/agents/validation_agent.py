"""Data Validation Agent (Buổi 4, dùng lại ở Buổi 5).

profile dữ liệu -> LLM đề xuất rule (YAML) -> kiểm tra rule hợp lệ ->
chạy thử (dry-run) để biết mỗi rule bắt bao nhiêu dòng -> lưu vào
quality_rules/suggested/ ở trạng thái PENDING_REVIEW + yêu cầu phê duyệt.
Agent không tự kích hoạt rule: người quyết định rule nào thành "luật".
"""

from __future__ import annotations

import json
from datetime import date

import yaml

from .. import prompt_lib
from ..config import PATHS
from ..etl.extract import read_source
from ..llm import LLM
from ..quality.engine import RuleError, run_checks, validate_rule
from ..quality.profiler import profile_frame
from .governance import ApprovalStore, AuditLog


def suggest_rules(table: str = "transactions", llm: LLM | None = None) -> dict:
    llm = llm or LLM()
    df = read_source(PATHS.raw, table)
    messages = prompt_lib.load("dq.suggest_rules").render(
        table=table,
        profile=json.dumps(profile_frame(df, table), ensure_ascii=False),
        business_context="Đối soát giao dịch thanh toán với ngân hàng; tiền là số nguyên VND",
    )
    text = llm.chat("dq_suggest_rules", messages).text
    rules = yaml.safe_load(text.split("```yaml")[1].split("```")[0])["rules"]

    accepted, rejected = [], []
    for rule in rules:
        rule.setdefault("table", table)
        try:
            validate_rule(rule)
            accepted.append(rule)
        except RuleError as e:
            rejected.append({"rule": rule, "why": str(e)})

    for rule, res in zip(accepted, run_checks(accepted, {table: df})["results"]):
        rule.update(dry_run_failed_rows=res["failed_rows"], dry_run_detail=res["detail"])

    target = PATHS.rules / "suggested" / f"{table}_{date.today():%Y%m%d}.yaml"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        yaml.safe_dump({"status": "PENDING_REVIEW", "rules": accepted}, allow_unicode=True, sort_keys=False), "utf-8"
    )
    file = target.relative_to(PATHS.root).as_posix()
    req = ApprovalStore().request(
        "activate_rules", {"file": file, "rules": accepted}, "validation_agent", "Kích hoạt rule do AI đề xuất"
    )
    AuditLog().write(
        "validation_agent", "rules_suggested", table=table, file=file, accepted=len(accepted), rejected=len(rejected)
    )
    return {"file": file, "accepted": accepted, "rejected": rejected, "approval": req["id"], "digest": req["digest"]}
