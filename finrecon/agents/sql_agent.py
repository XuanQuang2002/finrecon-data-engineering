"""SQL Agent cho Data Analysis (Buổi 3).

Vòng lặp có giới hạn (bounded loop), lấy cảm hứng từ ReAct và DIN-SQL self-correction:
  câu hỏi + schema + business rules  ->  LLM sinh SQL (JSON)
  -> guard + chạy read-only  -> lỗi? gửi lỗi lại cho LLM sửa (tối đa max_steps)
  -> đọc cột PII? dừng, tạo yêu cầu phê duyệt (human-in-the-loop)
"""
from __future__ import annotations

import json
import sqlite3

from .. import prompt_lib
from ..config import PATHS
from ..llm import LLM, LLMError
from .governance import ApprovalStore, AuditLog
from .guard import GuardError, SensitiveDataError, run_readonly
from .tools import BUSINESS_RULES, describe_schema


def ask(question: str, llm: LLM | None = None, max_steps: int = 3, approval_id: str | None = None) -> dict:
    llm = llm or LLM()
    allow_sensitive = bool(approval_id) and ApprovalStore().is_approved(approval_id)
    messages = prompt_lib.load("sql.generate").render(
        schema=describe_schema(), question=question, dialect="SQLite", business_rules=BUSINESS_RULES)
    trace = []
    for step in range(1, max_steps + 1):
        resp = llm.chat("sql_generate", messages)
        try:
            out = resp.json()
            sql = out["sql"]
        except (LLMError, KeyError) as e:
            trace.append({"step": step, "error": f"JSON không hợp lệ: {e}"})
            messages += [{"role": "assistant", "content": resp.text},
                         {"role": "user", "content": 'Chỉ trả về DUY NHẤT JSON {"sql", "explanation", "assumptions"}.'}]
            continue
        AuditLog().write("sql_agent", "tool_call", tool="run_sql", step=step, question=question, sql=sql)
        try:
            res = run_readonly(PATHS.warehouse, sql, allow_sensitive=allow_sensitive)
        except SensitiveDataError as e:  # phải bắt trước GuardError (lớp cha)
            trace.append({"step": step, "sql": sql, "error": str(e)})
            req = ApprovalStore().request("read_sensitive", {"question": question, "sql": sql},
                                          "sql_agent", str(e))
            return {"status": "NEEDS_APPROVAL", "approval": req["id"], "digest": req["digest"],
                    "sql": sql, "trace": trace, "message": "Truy vấn chạm PII — cần người duyệt"}
        except (GuardError, sqlite3.Error) as e:
            trace.append({"step": step, "sql": sql, "error": str(e)})
            messages += [{"role": "assistant", "content": json.dumps(out, ensure_ascii=False)},
                         {"role": "user", "content": f"SQL bị lỗi khi chạy: {e}\nSửa lại, chỉ trả về JSON."}]
            continue
        trace.append({"step": step, "sql": sql, "row_count": len(res["rows"])})
        result = {"status": "OK", "sql": sql, "explanation": out.get("explanation", ""),
                  "assumptions": out.get("assumptions", []), "rows": res["rows"], "trace": trace}
        (PATHS.ensure().output / "sql_agent_last.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2, default=str), "utf-8")
        return result
    return {"status": "FAILED", "trace": trace,
            "message": f"Không ra SQL hợp lệ sau {max_steps} bước — chuyển cho data team xử lý"}
