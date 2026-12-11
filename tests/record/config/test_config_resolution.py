"""The key `tracker.resolution-text`: how a pull resolves an edit of a text, ask unless set.

Held: the tool config_set of fgraph mcp refuses it, since under record fgraph overwrites a text
other people wrote in the team's tracker.
"""

import re

import pytest

from flowgraph.across.record_setting import show_config, with_setting
from flowgraph.mcp.record import RECORD_TOOLS
from flowgraph.mcp.tools import ToolArgumentsError, command_of
from flowgraph.record.config import ConfigError, make_config
from flowgraph.record.config_file import Resolution
from flowgraph.record.config_key import TRACKER_RESOLUTION_TEXT
from flowgraph.record.config_text import settings_text


@pytest.mark.edge
@pytest.mark.parametrize("text", ["", "[tracker]\n"], ids=["no-table", "no-key"])
def test_the_resolution_of_text_is_ask_unless_the_file_names_it(text: str) -> None:
    assert make_config(text).tracker.resolution_text is Resolution.ASK


@pytest.mark.edge
@pytest.mark.parametrize("word", ["record", "tracker", "ask"])
def test_the_resolution_of_text_is_the_word_the_file_writes(word: str) -> None:
    held = make_config(f'[tracker]\nresolution-text = "{word}"\n')
    assert held.tracker.resolution_text is Resolution(word)


@pytest.mark.edge
def test_a_word_no_resolution_names_is_refused_saying_what_it_takes() -> None:
    with pytest.raises(ConfigError) as refused:
        make_config('[tracker]\nresolution-text = "maybe"\n')
    assert str(refused.value) == (
        'tracker.resolution-text is "maybe": it takes record, tracker or ask'
    )


@pytest.mark.view
def test_the_key_is_listed_last_at_ask() -> None:
    assert show_config(make_config("")).splitlines()[-1] == 'tracker.resolution-text = "ask"'


@pytest.mark.view
def test_a_set_of_tracker_is_read_back_as_tracker() -> None:
    after = with_setting({}, TRACKER_RESOLUTION_TEXT, "tracker")
    assert make_config(settings_text(after)).tracker.resolution_text is Resolution.TRACKER


@pytest.mark.view
def test_a_config_set_of_the_resolution_of_text_is_refused_as_held() -> None:
    tool = next(each for each in RECORD_TOOLS if each.name == "config_set")
    line = (
        "refused: tracker.resolution-text is the developer's to set;"
        " run `fgraph config set tracker.resolution-text VALUE` yourself"
    )
    arguments = {"directory": "/src/project", "key": "tracker.resolution-text", "value": "record"}
    with pytest.raises(ToolArgumentsError, match="^" + re.escape(line) + "$"):
        command_of(tool, arguments)
