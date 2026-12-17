"""The document of shortfall: the format is chosen before the record is read."""

import json
from typing import cast

import pytest

from flowgraph.graph import FormatError
from flowgraph.parser.refusals import REFUSED
from flowgraph.shortfall.docs import Doc
from flowgraph.shortfall.document import (
    READERS,
    ShortfallFormatError,
    shortfall_output,
)
from flowgraph.shortfall.model import Finding, Kind
from flowgraph.store.store import Store

pytestmark = pytest.mark.view

STORE = cast(Store, object())  # never read: a reader is faked and the refusal comes first


def holds_none(path: str) -> bool:
    """A disk on which no path exists; no reader faked here asks it."""
    return False


def no_docs() -> list[Doc]:
    """A listing of no docs; no reader faked here asks it."""
    return []


def test_the_json_holds_every_kind_of_the_registry_with_its_findings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    found = [Finding("S-0001", "backlog", "a title")]
    monkeypatch.setitem(
        READERS, Kind.ITEM_ABOUT_NO_TERM, lambda store, exists, listing, modules: found
    )
    monkeypatch.setitem(
        READERS, Kind.TERM_NOTHING_IS_ABOUT, lambda store, exists, listing, modules: []
    )
    monkeypatch.setitem(
        READERS, Kind.STANDING_LINE_BARE, lambda store, exists, listing, modules: []
    )
    monkeypatch.setitem(
        READERS, Kind.STANDING_LINE_PATH_GONE, lambda store, exists, listing, modules: []
    )
    monkeypatch.setitem(
        READERS, Kind.DOC_NO_STANDING_LINE, lambda store, exists, listing, modules: []
    )
    monkeypatch.setitem(READERS, Kind.TERM_NO_MODULE, lambda store, exists, listing, modules: [])
    monkeypatch.setitem(READERS, Kind.PACKAGE_NO_TERM, lambda store, exists, listing, modules: [])
    assert json.loads(shortfall_output("json", STORE, holds_none, no_docs)) == {
        "kinds": [
            {
                "kind": "item-about-no-term",
                "found": [{"subject": "S-0001", "bucket": "backlog", "title": "a title"}],
            },
            {"kind": "term-nothing-is-about", "found": []},
            {"kind": "standing-line-no-file-no-term", "found": []},
            {"kind": "standing-line-path-gone", "found": []},
            {"kind": "doc-no-standing-line", "found": []},
            {"kind": "term-no-module", "found": []},
            {"kind": "package-no-term", "found": []},
        ],
        "src_read": False,
    }


def test_the_text_lists_a_kind_found_nothing_with_the_count_0(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(
        READERS, Kind.ITEM_ABOUT_NO_TERM, lambda store, exists, listing, modules: []
    )
    monkeypatch.setitem(
        READERS, Kind.TERM_NOTHING_IS_ABOUT, lambda store, exists, listing, modules: []
    )
    monkeypatch.setitem(
        READERS, Kind.STANDING_LINE_BARE, lambda store, exists, listing, modules: []
    )
    monkeypatch.setitem(
        READERS, Kind.STANDING_LINE_PATH_GONE, lambda store, exists, listing, modules: []
    )
    monkeypatch.setitem(
        READERS, Kind.DOC_NO_STANDING_LINE, lambda store, exists, listing, modules: []
    )
    monkeypatch.setitem(READERS, Kind.TERM_NO_MODULE, lambda store, exists, listing, modules: [])
    monkeypatch.setitem(READERS, Kind.PACKAGE_NO_TERM, lambda store, exists, listing, modules: [])
    assert shortfall_output("text", STORE, holds_none, no_docs) == (
        "item-about-no-term (0)\nterm-nothing-is-about (0)\nstanding-line-no-file-no-term (0)\n"
        "standing-line-path-gone (0)\ndoc-no-standing-line (0)\nterm-no-module (0)\n"
        "package-no-term (0)\n"
        "nothing was read under src/: term-no-module and package-no-term list nothing\n"
    )


def test_a_format_that_is_none_is_refused_naming_the_word_and_the_two_formats() -> None:
    with pytest.raises(ShortfallFormatError, match="'xml' is not text or json"):
        shortfall_output("xml", STORE, holds_none, no_docs)


def test_a_format_refusal_is_listed_in_refusals_of_its_own() -> None:
    assert ShortfallFormatError in REFUSED
    assert not issubclass(ShortfallFormatError, FormatError)
