"""Buổi 3 — Lab 3.3: test tự viết cho static_check (ghi lại cả giới hạn)."""
from finrecon.agents.etl_agent import static_check


def test_from_import_system_is_blocked():
    code = "from os import system\ndef f(tx):\n    system('ls')\n    return tx"
    assert "import không cho phép: os" in static_check(code, "f")


def test_getattr_builtins_eval_bypasses_static_check():
    """GIỚI HẠN: kiểm tra theo tên tĩnh nên không bắt được eval ghép chuỗi qua getattr."""
    code = 'def f(tx):\n    return getattr(__builtins__, "ev" + "al")("1")'
    assert static_check(code, "f") == []
