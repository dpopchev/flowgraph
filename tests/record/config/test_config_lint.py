"""The key `development.lint`: the command a completion runs on a Task's files, none unless set."""

import pytest

from flowgraph.record.config import DEVELOPMENT_LINT, ConfigError, make_config

pytestmark = pytest.mark.edge


@pytest.mark.parametrize("text", ["", "[development]\n"], ids=["no-table", "no-key"])
def test_the_lint_is_none_unless_the_file_names_it(text: str) -> None:
    assert make_config(text).development.lint is None


def test_the_lint_is_the_command_the_file_writes() -> None:
    held = make_config('[development]\nlint = "ruff check"\n')
    assert held.development.lint == "ruff check"


def test_a_blank_lint_is_refused_naming_the_key() -> None:
    with pytest.raises(ConfigError, match=r"development\.lint"):
        make_config('[development]\nlint = " "\n')


def test_the_key_is_named_development_lint() -> None:
    assert DEVELOPMENT_LINT == "development.lint"
