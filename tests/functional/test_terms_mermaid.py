"""The criterion of S-0296: fgraph terms --format mermaid reads the vocabulary as a Mermaid diagram.

Run end to end as a process on a record in a temporary directory: the terms invoice, credit-note
and invoice-line, credit-note is-a invoice and invoice-line part-of invoice. The strict mark holds
every test until the format is wired by T-1694; each test asserts what the format must give.
"""

from pathlib import Path

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

MARK = pytest.mark.xfail(strict=True, reason="fgraph terms takes no --format mermaid until T-1694")

SCRIPT = (
    ("add", "term", "invoice", "--means", "a bill issued to a customer for goods or services"),
    ("add", "term", "credit-note", "--means", "an invoice that refunds an earlier one"),
    ("add", "term", "invoice-line", "--means", "one item of an invoice"),
    ("relate", "credit-note", "is-a", "invoice"),
    ("relate", "invoice-line", "part-of", "invoice"),
)
DIAGRAM = (
    "flowchart TD\n"
    '  t_credit_note["credit-note"]\n'
    '  t_invoice["invoice"]\n'
    '  t_invoice_line["invoice-line"]\n'
    "  t_credit_note -->|is-a| t_invoice\n"
    "  t_invoice_line -->|part-of| t_invoice\n"
)
ONE_TERM = 'flowchart TD\n  t_invoice["invoice"]\n'
EMPTY = "flowchart TD\n"


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A record of the three terms and their two relations, each command asserted to exit 0."""
    for argv in SCRIPT:
        assert fgraph([*argv], tmp_path).status == 0
    return tmp_path


@pytest.fixture
def empty(tmp_path: Path) -> Path:
    """A record with no term."""
    return tmp_path


@MARK
def test_the_command_prints_the_diagram_of_the_three_terms_and_their_relations(
    record: Path,
) -> None:
    outcome = fgraph(["terms", "--format", "mermaid"], record)
    assert (outcome.status, outcome.out) == (0, DIAGRAM)


@MARK
def test_the_names_given_narrow_the_diagram_to_their_node_and_no_edge_to_an_undrawn_term(
    record: Path,
) -> None:
    outcome = fgraph(["terms", "--format", "mermaid", "invoice"], record)
    assert (outcome.status, outcome.out) == (0, ONE_TERM)


@MARK
def test_a_record_with_no_term_prints_the_first_line_alone_and_exits_with_zero(
    empty: Path,
) -> None:
    outcome = fgraph(["terms", "--format", "mermaid"], empty)
    assert (outcome.status, outcome.out) == (0, EMPTY)


@MARK
def test_another_format_is_refused_with_exit_two_naming_text_json_and_mermaid(
    record: Path,
) -> None:
    refused = fgraph(["terms", "--format", "xml"], record)
    last = refused.err.splitlines()[-1:]
    assert refused.status == 2
    assert last and all(word in last[0] for word in ("text", "json", "mermaid"))
