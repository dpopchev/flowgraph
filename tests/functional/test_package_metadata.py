"""The expected of B-0040: the metadata says what fgraph is, its license and where its source is.

Read from the installed package, which the build backend writes from pyproject.toml as it writes
the METADATA of a wheel, so no build runs here.
"""

import importlib.metadata
from typing import Any

import pytest

pytestmark = pytest.mark.functional

METADATA = importlib.metadata.metadata("flowgraph")
XFAIL = pytest.mark.xfail(
    strict=True, reason="B-0040: the metadata of the package is the placeholder of uv init"
)


def test_the_name_is_flowgraph() -> None:
    assert METADATA.get_all("Name") == ["flowgraph"]


@XFAIL
def test_the_summary_says_what_fgraph_is() -> None:
    assert METADATA.get_all("Summary") == ["flowgraph keeps the record of a project's work."]


@XFAIL
def test_the_license_is_mit() -> None:
    assert METADATA.get_all("License-Expression") == ["MIT"]


@XFAIL
def test_the_license_file_is_named() -> None:
    assert METADATA.get_all("License-File") == ["LICENSE"]


@XFAIL
def test_the_repository_is_linked() -> None:
    assert METADATA.get_all("Project-URL") == ["Repository, https://github.com/dpopchev/flowgraph"]


@XFAIL
def test_the_classifiers_are_the_five_named() -> None:
    expected: list[Any] = [
        "Development Status :: 3 - Alpha",
        "Environment :: Console",
        "Intended Audience :: Developers",
        "Programming Language :: Python :: 3.14",
        "Topic :: Software Development",
    ]
    assert METADATA.get_all("Classifier") == expected
