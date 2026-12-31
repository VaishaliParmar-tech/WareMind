"""Keeps the code easy to read and reuse: no long functions, and routers do not borrow queries from each other."""
import ast
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "app"
LIMIT = 40  # lines


def test_functions_stay_small():
    long = [f"{path.relative_to(APP)}:{node.lineno} {node.name}"
            for path in APP.rglob("*.py")
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
            if isinstance(node, ast.FunctionDef) and node.end_lineno - node.lineno + 1 > LIMIT]
    assert not long, f"Split these into smaller functions: {long}"


def test_list_helpers_are_written_once():
    for path in (APP / "routers").glob("*.py"):
        code = path.read_text(encoding="utf-8")
        for copied in (".icontains(", "def paged(", "def count(model"):
            assert copied not in code, f"{path.name}: use app/core/query.py instead of {copied}"
