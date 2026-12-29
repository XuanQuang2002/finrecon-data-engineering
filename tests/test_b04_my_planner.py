"""Buổi 4 — Lab 4.2: test tự viết, publish_report phải ở cuối kế hoạch."""
import json

from finrecon.agents import orchestrator
from finrecon.llm import LLMResponse


class FakeLLM:
    def chat(self, task, messages):
        steps = [{"tool": t} for t in ("run_pipeline", "publish_report", "document")]
        return LLMResponse(json.dumps({"steps": steps}), "fake", "fake", 0)


def test_planner_blocks_publish_not_last():
    r = orchestrator.plan("bất kỳ", llm=FakeLLM())
    assert not r["approved_to_run"]
    assert r["violations"] == ["publish_report phải là bước cuối cùng"]
