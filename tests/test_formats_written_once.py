"""The formats text, json and mermaid are the members of OutputFormat, read from the source.

A module holds a format as a quoted word only where the word is no format: a quoted format in a
constant, a tuple, a comparison or a call is the Enum written out again, and fails here naming
the line. A command refuses a format it does not take with a line of its own, built from the
members, so the lines are the words it printed before.
"""

import pytest

from flowgraph.across import term_document
from flowgraph.output_format import OutputFormat
from flowgraph.shortfall import document as shortfall_document
from tests.test_kinds_written_once import PACKAGE, written

pytestmark = pytest.mark.edge  # each test reads the files of the package on the disk

# The words of the formats: the one place a test writes them out is the Enum itself.
WORDS = frozenset(member.value for member in OutputFormat)


def in_modules(*names: str) -> dict[str, list[int]]:
    """The lines that write a format in each of the modules under src/flowgraph, by module."""
    found = {name: written((PACKAGE / name).read_text(encoding="utf-8"), WORDS) for name in names}
    return {name: lines for name, lines in found.items() if lines}


def test_output_format_holds_text_json_and_mermaid_in_that_order() -> None:
    assert list(OutputFormat) == ["text", "json", "mermaid"]
    assert f"{OutputFormat.MERMAID}" == "mermaid"


def test_a_quoted_format_is_found_in_a_constant_a_tuple_and_a_comparison() -> None:
    source = "A = 'text'\nB = ('json', 'mermaid')\nc = x.format == 'json'\n"
    assert written(source, WORDS) == [1, 2, 3]


def test_a_member_a_docstring_a_dict_key_and_a_longer_word_are_no_quoted_format() -> None:
    source = (
        '"""The text."""\nformat_ = OutputFormat.TEXT\nfields = {"text": 1}\n'
        'say = "text of a line"\nend = ".json"\n'
    )
    assert written(source, WORDS) == []


def test_terms_and_shortfall_keep_no_enum_of_their_own() -> None:
    assert not hasattr(term_document, "TermsFormat")
    assert not hasattr(shortfall_document, "ShortfallFormat")


def test_status_show_flow_and_the_modules_that_read_them_write_no_format() -> None:
    assert (
        in_modules(
            "status/document.py",
            "status/show_document.py",
            "status/flow_report.py",
            "status/flow_term.py",
            "status/view.py",
            "store_views.py",
            "about/line.py",
            "across/feature_item.py",
            "parser/flow.py",
            "parser/item_commands.py",
        )
        == {}
    )


def test_terms_shortfall_and_their_parsers_write_no_format() -> None:
    assert (
        in_modules(
            "across/term_document.py",
            "shortfall/document.py",
            "shortfall/since.py",
            "parser/shortfall.py",
            "parser/terms.py",
        )
        == {}
    )
