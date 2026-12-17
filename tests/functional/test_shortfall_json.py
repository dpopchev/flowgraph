"""The criterion of S-0230, as JSON: fgraph shortfall --format json prints one JSON document.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
FOUND = {"subject": "S-0001", "bucket": "backlog", "title": "an untagged story"}


def test_shortfall_json_prints_the_kinds_with_what_each_found(tmp_path: Path) -> None:
    fgraph(["add", "story", "an untagged story", *CRITERION], tmp_path)
    listed = fgraph(["shortfall", "--format", "json"], tmp_path)
    assert (listed.status, json.loads(listed.out)) == (
        0,
        {
            "kinds": [
                {"kind": "item-about-no-term", "found": [FOUND]},
                {"kind": "term-nothing-is-about", "found": []},
                {"kind": "standing-line-no-file-no-term", "found": []},
                {"kind": "standing-line-path-gone", "found": []},
                {"kind": "doc-no-standing-line", "found": []},
                {"kind": "term-no-module", "found": []},
                {"kind": "package-no-term", "found": []},
            ],
            "src_read": False,
        },
    )


def test_shortfall_json_prints_a_kind_that_found_nothing_with_an_empty_list(
    tmp_path: Path,
) -> None:
    fgraph(["add", "term", "widget", "--means", "a part that holds"], tmp_path)
    listed = fgraph(["shortfall", "--format", "json"], tmp_path)
    assert json.loads(listed.out) == {
        "kinds": [
            {"kind": "item-about-no-term", "found": []},
            {
                "kind": "term-nothing-is-about",
                "found": [{"bucket": None, "subject": "widget", "title": "a part that holds"}],
            },
            {"kind": "standing-line-no-file-no-term", "found": []},
            {"kind": "standing-line-path-gone", "found": []},
            {"kind": "doc-no-standing-line", "found": []},
            {"kind": "term-no-module", "found": []},
            {"kind": "package-no-term", "found": []},
        ],
        "src_read": False,
    }


def test_shortfall_json_is_indented_by_two_with_sorted_keys(tmp_path: Path) -> None:
    fgraph(["add", "term", "widget", "--means", "a part that holds"], tmp_path)
    listed = fgraph(["shortfall", "--format", "json"], tmp_path)
    assert listed.out == (
        '{\n  "kinds": [\n    {\n      "found": [],\n'
        '      "kind": "item-about-no-term"\n    },\n    {\n      "found": [\n'
        '        {\n          "bucket": null,\n          "subject": "widget",\n'
        '          "title": "a part that holds"\n        }\n      ],\n'
        '      "kind": "term-nothing-is-about"\n    },\n    {\n      "found": [],\n'
        '      "kind": "standing-line-no-file-no-term"\n    },\n    {\n      "found": [],\n'
        '      "kind": "standing-line-path-gone"\n    },\n    {\n      "found": [],\n'
        '      "kind": "doc-no-standing-line"\n    },\n    {\n      "found": [],\n'
        '      "kind": "term-no-module"\n    },\n    {\n      "found": [],\n'
        '      "kind": "package-no-term"\n    }\n  ],\n  "src_read": false\n}\n'
    )


def test_shortfall_refuses_another_format_naming_the_word_and_the_formats(tmp_path: Path) -> None:
    fgraph(["add", "term", "widget", "--means", "a part that holds"], tmp_path)
    refused = fgraph(["shortfall", "--format", "xml"], tmp_path)
    assert (refused.status, refused.out, refused.err.splitlines()[-1]) == (
        2,
        "",
        "fgraph: error: --format 'xml' is not text or json, the two formats of shortfall",
    )
