"""The token of the tracker, read from the file tracker.token-file names."""

from pathlib import Path

import pytest

from flowgraph.tracker.token import TokenMissingError, read_token

pytestmark = pytest.mark.edge


def test_the_token_is_the_text_of_the_file_without_its_blanks(tmp_path: Path) -> None:
    (tmp_path / "token.txt").write_text("  a-token\n", encoding="utf-8")
    assert read_token(tmp_path / "token.txt") == "a-token"


def test_a_missing_file_is_refused_naming_its_path(tmp_path: Path) -> None:
    with pytest.raises(TokenMissingError, match=str(tmp_path / "none.txt")):
        read_token(tmp_path / "none.txt")


def test_an_empty_file_is_refused_naming_its_path(tmp_path: Path) -> None:
    (tmp_path / "token.txt").write_text("\n", encoding="utf-8")
    with pytest.raises(TokenMissingError, match=str(tmp_path / "token.txt")):
        read_token(tmp_path / "token.txt")


def test_a_path_under_home_is_read_with_the_tilde_expanded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    (tmp_path / "token.txt").write_text("a-token\n", encoding="utf-8")
    assert read_token(Path("~/token.txt")) == "a-token"
