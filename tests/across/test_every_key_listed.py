"""Every key of the configuration file is listed by fgraph config show, or a test fails."""

import pytest
from pydantic import BaseModel

from flowgraph.across.record_setting import KEYS
from flowgraph.record.config_file import ConfigFile

pytestmark = pytest.mark.view


def _dotted_keys() -> list[str]:
    """The dotted name of every key of the file: its table, then the key's alias or name."""
    return [
        f"{table}.{key.alias or name}"
        for table, layer in ConfigFile.model_fields.items()
        for name, key in _model(layer.annotation).model_fields.items()
    ]


def _model(annotation: object) -> type[BaseModel]:
    """The table model of a layer of the file."""
    assert isinstance(annotation, type) and issubclass(annotation, BaseModel)
    return annotation


LISTED = {key.name for key in KEYS}


@pytest.mark.parametrize("key", _dotted_keys())
def test_the_key_is_one_of_the_keys_show_config_lists(key: str) -> None:
    assert key in LISTED
