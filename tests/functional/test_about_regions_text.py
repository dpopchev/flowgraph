"""The criterion of S-0391: a region the configuration lists is read by fgraph about TERM --domains
as the source folder is, a folder of text files included, and the references and the inputs
between the folders are listed as `relates` and `related by`.

Run end to end on a record and a repository with no source folder, a folder chapters with 10_search
and 20_validity of text files and a folder lib with a Python package, on the fake of the port of
git, tests/functional/fake_git.py; no git process is started.
"""

import json
from collections.abc import Sequence
from pathlib import Path

import pytest

from flowgraph.record import CONFIG
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

SEARCH = ["add", "term", "search", "--means", "the walk over candidates"]
VALIDITY = ["add", "term", "validity", "--means", "whether a result may be trusted"]
LIB = "class Search:\n    query: str\n    depth: int\n"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test."""
    return fgraph_on_fake(argv, cwd, repo)


def write(root: Path, path: str, text: str) -> None:
    """Write the text to the path under root, its folders made."""
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """A record with the terms search and validity, a repository with no source folder, and the
    regions set to chapters and lib: a file of 20_validity refers to labels of 10_search and inputs
    one of its files, a file of 10_search inputs another of its own, and lib holds a module search.
    """
    path = repo.checkout
    for argv in (SEARCH, VALIDITY):
        assert fgraph(argv, path, repo).status == 0
    write(
        path,
        "chapters/10_search/intro.tex",
        "\\chapter{Search}\\label{ch:search}\n\\section{The walk}\\label{sec:walk}\n"
        "\\input{chapters/10_search/bounds}\n",
    )
    write(path, "chapters/10_search/bounds.tex", "\\section{Bounds}\\label{sec:bounds}\n")
    write(
        path,
        "chapters/20_validity/rules.tex",
        "\\chapter{Validity}\\label{ch:validity}\n"
        "\\cref{ch:search,sec:walk} and \\ref{ch:validity}; \\input{bounds}\n% \\ref{sec:bounds}\n",
    )
    write(path, "lib/mathlib/search.py", LIB)
    assert fgraph(["config", "set", "about.regions", "chapters, lib"], path, repo).status == 0
    return path


def test_search_lists_the_folder_and_the_module_and_names_validity_as_the_domain_that_refers(
    checkout: Path, repo: FakeGit
) -> None:
    about = fgraph(["about", "search", "--domains"], checkout, repo)
    assert (about.status, about.out) == (
        0,
        "search\n"
        "  means  the walk over candidates\n"
        "  domains (2)\n"
        "    chapters/10_search\n"
        "      home  chapters/10_search/\n"
        "        headings\n"
        "          Bounds\n"
        "          Search\n"
        "          The walk\n"
        "        labels\n"
        "          sec:bounds\n"
        "          ch:search\n"
        "          sec:walk\n"
        "      related by  chapters/20_validity\n"
        "        ch:search\n"
        "        sec:walk\n"
        "        input  chapters/10_search/bounds.tex\n"
        "    lib/mathlib/search.py\n"
        "      home  lib/mathlib/search.py\n"
        "        Search\n"
        "          query: str\n"
        "          depth: int\n"
        "      no other state\n"
        "      relates to no other term\n",
    )


def test_validity_names_search_as_the_domain_it_refers_to_by_the_labels_and_the_input(
    checkout: Path, repo: FakeGit
) -> None:
    about = fgraph(["about", "validity", "--domains"], checkout, repo)
    assert (about.status, about.out) == (
        0,
        "validity\n"
        "  means  whether a result may be trusted\n"
        "  domains (1)\n"
        "    chapters/20_validity\n"
        "      home  chapters/20_validity/\n"
        "        headings\n"
        "          Validity\n"
        "        labels\n"
        "          ch:validity\n"
        "      relates\n"
        "        search  2 labels referred, 1 input\n"
        "          ch:search\n"
        "          sec:walk\n"
        "          input  chapters/10_search/bounds.tex\n",
    )


def test_the_json_listing_holds_the_references_of_each_domain(
    checkout: Path, repo: FakeGit
) -> None:
    about = fgraph(["about", "validity", "--domains", "--format", "json"], checkout, repo)
    [domain] = json.loads(about.out)["domains"]
    assert domain["references"]["relates"] == [
        {
            "term": "search",
            "labels": ["ch:search", "sec:walk"],
            "labels_folded": 0,
            "inputs": ["chapters/10_search/bounds.tex"],
            "inputs_folded": 0,
        }
    ]
    by = json.loads(
        fgraph(["about", "search", "--domains", "--format", "json"], checkout, repo).out
    )
    assert [one["domain"] for one in by["domains"][0]["references"]["related_by"]] == [
        "chapters/20_validity"
    ]


def test_a_file_git_ignores_inside_a_region_is_in_no_listing_and_relates_nothing(
    checkout: Path, repo: FakeGit
) -> None:
    repo.ignore("build")
    write(checkout, "chapters/10_search/build/out.tex", "\\label{sec:built}\\ref{ch:validity}\n")
    write(checkout, "chapters/20_validity/build/out.tex", "\\ref{sec:built}\n")
    for term in ("search", "validity"):
        about = fgraph(["about", term, "--domains"], checkout, repo)
        assert "sec:built" not in about.out and "out.tex" not in about.out
    about = fgraph(["about", "validity", "--domains"], checkout, repo)
    assert "related by" not in about.out


def test_with_the_key_not_set_the_source_folder_is_the_one_region(repo: FakeGit) -> None:
    path = repo.checkout
    assert fgraph(SEARCH, path, repo).status == 0
    write(path, "src/shop/search.py", LIB)
    write(path, "chapters/10_search/intro.tex", "\\chapter{Search}\n")
    about = fgraph(["about", "search", "--domains"], path, repo)
    assert (about.status, about.out.splitlines()[3]) == (0, "    src/shop/search.py")
    assert "chapters" not in about.out


def test_a_repository_with_no_source_folder_and_no_key_says_it_holds_no_region(
    repo: FakeGit,
) -> None:
    path = repo.checkout
    assert fgraph(SEARCH, path, repo).status == 0
    write(path, "chapters/10_search/intro.tex", "\\chapter{Search}\n")
    about = fgraph(["about", "search", "--domains"], path, repo)
    assert (about.status, about.out) == (
        0,
        "no region: no file in src/ (about.regions lists the regions)\n",
    )


def test_a_region_that_is_no_folder_is_refused_and_the_key_is_not_written(
    checkout: Path, repo: FakeGit
) -> None:
    refused = fgraph(["config", "set", "about.regions", "chapters, nowhere"], checkout, repo)
    assert (refused.status, refused.err.splitlines()[-1]) == (
        2,
        'fgraph: error: about.regions is "chapters, nowhere": nowhere is no folder of the'
        " repository root",
    )
    assert "nowhere" not in (checkout / ".fgraph" / CONFIG).read_text(encoding="utf-8")


def test_a_folder_with_both_text_and_python_relates_by_both_under_one_relates_line(
    checkout: Path, repo: FakeGit
) -> None:
    write(
        checkout,
        "chapters/20_validity/validity.py",
        "from mathlib.search import Search\n\n\nclass Validity:\n    ok: bool\n\n\n"
        "def trusted(found: Search) -> Validity: ...\n",
    )
    about = fgraph(["about", "validity", "--domains"], checkout, repo)
    lines = about.out.splitlines()
    assert about.status == 0
    assert lines.count("      relates") == 1
    after = lines[lines.index("      relates") + 1 :]
    assert after[0].startswith("        search  ") and "imported" in after[0]
    assert "          trusted  Search -> Validity" in after
    assert "        search  2 labels referred, 1 input" in after
    assert lines.index("          trusted  Search -> Validity") < lines.index(
        "        search  2 labels referred, 1 input"
    )
