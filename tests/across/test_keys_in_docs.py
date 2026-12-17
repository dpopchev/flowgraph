"""The key lists of the two docs hold every key fgraph config show lists, in its order."""

import re
from pathlib import Path

import pytest

from flowgraph.across.record_setting import KEYS
from flowgraph.record.config_key import TRACKER_BUCKETS, TRACKER_KINDS

pytestmark = pytest.mark.view

DOCS = Path(__file__).parents[2] / "docs"
# The opening of the item of the model that lists the keys, and the next item.
OPENING = "- The keys built are the ones `fgraph config show` lists"
NEXT_ITEM = "\n- "
# A family of keys the item names once, by its pattern.
FAMILIES = {
    "tracker.type-KIND": [f"tracker.type-{kind}" for kind in TRACKER_KINDS],
    "tracker.state-BUCKET": [f"tracker.state-{bucket}" for bucket in TRACKER_BUCKETS],
    "tracker.tag-KIND": [f"tracker.tag-{kind}" for kind in TRACKER_KINDS],
}
LISTED = [key.name for key in KEYS]


def _model_keys() -> list[str]:
    """The keys the item of the model names, a family expanded, in the order it names them."""
    text = (DOCS / "domain-model.md").read_text(encoding="utf-8")
    start = text.index(OPENING)
    item = text[start + len(OPENING) :].split(NEXT_ITEM)[0]
    names = re.findall(r"`([a-z][a-z_.-]*(?:\.[a-zA-Z_-]+))`", item)
    return [key for name in names for key in FAMILIES.get(name, [name])]


def _table_keys() -> list[str]:
    """The keys of the first column of the table of fgraph config set, in its order."""
    lines = (DOCS / "reference.md").read_text(encoding="utf-8").splitlines()
    rows = [line for line in lines if line.startswith("| `") and "fgraph config set " in line]
    return [row.split("`")[1] for row in rows]


def test_the_item_of_the_model_names_every_key_show_lists_in_its_order() -> None:
    assert _model_keys() == LISTED


def test_the_table_of_the_reference_names_every_key_show_lists_in_its_order() -> None:
    assert _table_keys() == LISTED
