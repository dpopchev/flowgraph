"""The one ExternalName type lives in flowgraph.work_item.external_name and nowhere else."""

import importlib

import pytest

from flowgraph.work_item.external_name import (
    ExternalName,
    ExternalNameError,
    make_external_name,
)


def test_make_external_name_keeps_the_text() -> None:
    """A name that is not blank is kept as written."""
    assert make_external_name("AB#123") == "AB#123"


@pytest.mark.parametrize("text", ["", "   "])
def test_make_external_name_refuses_a_blank_name(text: str) -> None:
    """A blank name raises ExternalNameError."""
    with pytest.raises(ExternalNameError):
        make_external_name(text)


def test_external_name_is_a_str_newtype() -> None:
    """ExternalName is the NewType of str, so a name reads as its text."""
    assert ExternalName("AB#1") == "AB#1"


def test_item_external_module_is_gone() -> None:
    """The old module flowgraph.item.external no longer exists."""
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("flowgraph.item.external")
