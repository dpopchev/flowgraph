"""The criterion of S-0396: fgraph about TERM --domains lists a folder of text files named after
the term as a domain, with its headings and its labels.

Run end to end on a record and a repository of text, a folder chapters with 10_search and
20_validity and a folder lib with a Python package, on the fake of the port of git.
"""

from collections.abc import Sequence
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

SEARCH = ["add", "term", "search", "--means", "the walk over candidates"]
VALIDITY = ["add", "term", "validity", "--means", "whether a result may be trusted"]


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
    """A record with the terms search and validity, and a repository with no source folder: the
    folders chapters/10_search (with a folder of figures) and chapters/20_validity of text files,
    and lib/mathlib with a module search; the regions are chapters and lib."""
    path = repo.checkout
    for argv in (SEARCH, VALIDITY):
        assert fgraph(argv, path, repo).status == 0
    write(
        path,
        "chapters/10_search/intro.tex",
        "\\chapter{Search}\\label{ch:search}\n"
        "% \\section{Hidden}\\label{sec:hidden}\n"
        "\\section{The walk over candidates}\\label{sec:walk}\n"
        "\\paragraph{Run-in} 50\\% of it\n",
    )
    write(path, "chapters/10_search/figures/one.png", "")
    write(path, "chapters/10_search/figures/one.tex", "\\label{fig:one}\n")
    write(
        path,
        "chapters/20_validity/rules.tex",
        "\\chapter{Validity}\\label{ch:validity}\n\\section*{Rules}\n",
    )
    write(path, "lib/mathlib/search.py", "class Search:\n    query: str\n    depth: int\n")
    assert fgraph(["config", "set", "about.regions", "chapters, lib"], path, repo).status == 0
    return path


def test_search_lists_the_folder_with_its_headings_and_labels_and_the_module_with_its_fields(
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
        "          Search\n"
        "          The walk over candidates\n"
        "        labels\n"
        "          fig:one\n"
        "          ch:search\n"
        "          sec:walk\n"
        "    lib/mathlib/search.py\n"
        "      home  lib/mathlib/search.py\n"
        "        Search\n"
        "          query: str\n"
        "          depth: int\n"
        "      no other state\n"
        "      relates to no other term\n",
    )


def test_validity_lists_its_folder_alone(checkout: Path, repo: FakeGit) -> None:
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
        "          Rules\n"
        "        labels\n"
        "          ch:validity\n",
    )


def test_more_than_ten_headings_show_the_first_ten_and_the_count_of_the_rest(
    checkout: Path, repo: FakeGit
) -> None:
    write(
        checkout,
        "chapters/20_validity/more.tex",
        "".join(f"\\section{{S{index:02d}}}\n" for index in range(11)),
    )
    about = fgraph(["about", "validity", "--domains"], checkout, repo)
    assert "          S09\n          3 more headings\n" in about.out


def test_a_text_file_git_ignores_is_not_read(checkout: Path, repo: FakeGit) -> None:
    repo.ignore("draft.tex")
    write(checkout, "chapters/10_search/draft.tex", "\\section{Ignored}\\label{sec:ignored}\n")
    about = fgraph(["about", "search", "--domains"], checkout, repo)
    assert "Ignored" not in about.out and "sec:ignored" not in about.out


def test_a_folder_with_text_and_python_is_one_domain_that_shows_both_reads(
    checkout: Path, repo: FakeGit
) -> None:
    write(checkout, "chapters/10_search/search.py", "class Search:\n    query: str\n")
    about = fgraph(["about", "search", "--domains"], checkout, repo)
    assert "  domains (2)\n" in about.out
    assert (
        "      home  chapters/10_search/\n"
        "        headings\n"
        "          Search\n"
        "          The walk over candidates\n"
        "        labels\n"
        "          fig:one\n"
        "          ch:search\n"
        "          sec:walk\n"
        "        Search  chapters/10_search/search.py\n"
        "          query: str\n"
    ) in about.out


def test_a_repository_whose_regions_hold_no_text_file_lists_what_it_listed(
    repo: FakeGit,
) -> None:
    path = repo.checkout
    assert fgraph(SEARCH, path, repo).status == 0
    write(path, "src/shop/search.py", "class Search:\n    query: str\n")
    about = fgraph(["about", "search", "--domains"], path, repo)
    assert about.out == (
        "search\n"
        "  means  the walk over candidates\n"
        "  domains (1)\n"
        "    src/shop/search.py\n"
        "      home  src/shop/search.py\n"
        "        Search\n"
        "          query: str\n"
        "      no other state\n"
        "      relates to no other term\n"
    )
