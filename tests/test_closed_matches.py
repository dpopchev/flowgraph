"""The matches that dispatch on a sum or an Enum are closed with assert_never, read with ast.

Each case names a module of src/flowgraph and the function whose last statement is the match: its
last case is `case _ as never` and its body is `assert_never(never)`, so a member added to the sum
or the Enum it dispatches on is an error of the type check (U-0146).
"""

import ast
from pathlib import Path

import pytest

SOURCE = Path(__file__).resolve().parents[1] / "src" / "flowgraph"


def _closed(module: str, function: str) -> bool:
    tree = ast.parse((SOURCE / module).read_text(encoding="utf-8"))
    [func] = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name == function
    ]
    last = func.body[-1]
    if not isinstance(last, ast.Match):
        return False
    case = last.cases[-1]
    pattern = ast.unparse(case.pattern)
    name = pattern.removeprefix("_ as ")
    return pattern != name and [ast.unparse(s) for s in case.body] == [f"assert_never({name})"]


CLOSED = [
    pytest.param("across/term_document.py", "terms_output", id="terms_format"),
    pytest.param("shortfall/document.py", "shortfall_output", id="shortfall_format"),
    pytest.param("status/next.py", "_can_start", id="next_row"),
    pytest.param("work_item/amend_criterion.py", "_spike_amended", id="spike_criterion"),
]


@pytest.mark.parametrize(("module", "function"), CLOSED)
def test_match_is_closed_with_assert_never(module: str, function: str) -> None:
    assert _closed(module, function)
