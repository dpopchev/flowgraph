"""The keys the tools config_set and config_unset refuse, as the pages list them, are the keys
HeldKey holds: a key added to one side alone fails a test (U-0156)."""

import re
from pathlib import Path

import pytest

from flowgraph.mcp.record import HeldKey

pytestmark = pytest.mark.functional

DOCS = Path(__file__).parents[2] / "docs"
HELD = sorted(key.value for key in HeldKey)
KEY = re.compile(r"[a-z]+\.[a-z_-]+")
# The sentence of each page that lists the keys config_set refuses, up to the words after the list.
SENTENCES = {
    "agents": r"it refuses (.*?), the developer's to set",
    "reference": r"config_set refuses (development\.approver.*?), the keys that hold",
    "domain-model": r"config_set refuses (development\.approver.*?), the same way",
}


def listed(name: str) -> list[str]:
    """The keys of the sentence of the page, the page with its line breaks as spaces."""
    text = " ".join((DOCS / f"{name}.md").read_text(encoding="utf-8").split())
    found = re.search(SENTENCES[name], text)
    return [] if found is None else KEY.findall(found.group(1))


@pytest.mark.parametrize("name", list(SENTENCES))
def test_the_keys_a_page_lists_as_refused_are_those_the_server_holds(name: str) -> None:
    assert sorted(listed(name)) == HELD
