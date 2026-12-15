"""A Risk in Backlog: its id counts per kind, it states a Hazard, and it is kept as its file."""

import tomllib
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.criterion import CriterionError, make_hazard, make_scenario
from flowgraph.item.id import (
    ItemIdError,
    id_spelled,
    kind_named,
    parse_placed_id,
    parse_shown_id,
)
from flowgraph.risk import RISK, is_risk_id, make_risk_id
from flowgraph.store.store import HELD_KINDS, KINDS, open_files
from flowgraph.work_item import WorkItemFileError, make_work_item

CREATED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
WATCHED = make_work_item(
    make_risk_id(1), "the push is refused", make_hazard("it exits 2", "two hours"), "", CREATED
)
FILE = Path("items") / "R-0001.toml"


@pytest.mark.model
def test_the_risk_is_held_beside_the_kinds_every_command_reads() -> None:
    assert (*KINDS, RISK) == HELD_KINDS


@pytest.mark.model
def test_a_risk_with_a_given_when_then_is_refused() -> None:
    with pytest.raises(
        CriterionError, match=r"^a Risk states a trigger and an impact, not a Given / When / Then$"
    ):
        make_work_item(make_risk_id(1), "a title", make_scenario("a", "b", "c"), "", CREATED)


@pytest.mark.model
@pytest.mark.parametrize(("text", "read"), [("r1", "R-0001"), ("R-1", "R-0001"), ("r-0", "r-0")])
def test_the_id_of_a_risk_is_read_in_every_spelling(text: str, read: str) -> None:
    assert id_spelled(text) == read


@pytest.mark.model
def test_a_text_is_the_id_of_a_risk_by_its_prefix() -> None:
    assert (is_risk_id("R-0001"), is_risk_id("S-0001"), is_risk_id("risk")) == (True, False, False)


@pytest.mark.model
def test_the_kind_is_found_by_its_noun() -> None:
    assert kind_named("risk") == RISK


@pytest.mark.model
def test_the_id_of_a_risk_is_read_where_every_held_kind_is() -> None:
    assert parse_shown_id("R-0001", HELD_KINDS) == make_risk_id(1)


@pytest.mark.model
def test_the_queue_places_no_risk() -> None:
    with pytest.raises(
        ItemIdError, match=r"^'R-0001' is no Story, Upkeep, Bug, Spike or Feature id$"
    ):
        parse_placed_id("R-0001")


@pytest.mark.edge
def test_the_file_of_a_risk_holds_no_response_for_none(tmp_path: Path) -> None:
    open_files(tmp_path).save_work_item(WATCHED)
    assert tomllib.loads((tmp_path / FILE).read_text("utf-8")) == {
        "id": "R-0001",
        "state": "backlog",
        "title": "the push is refused",
        "created": CREATED,
        "criterion": {"trigger": "it exits 2", "impact": "two hours"},
    }


@pytest.mark.edge
@pytest.mark.parametrize("response", [None, "watch"], ids=["none", "watch"])
def test_a_risk_reads_back_equal(response: str | None, tmp_path: Path) -> None:
    hazard = make_hazard("it exits 2", "two hours", response)
    risk = make_work_item(make_risk_id(1), "a title", hazard, "", CREATED)
    store = open_files(tmp_path)
    store.save_work_item(risk)
    assert store.load_work_item(make_risk_id(1)) == risk


@pytest.mark.edge
def test_a_file_of_a_risk_with_no_impact_is_refused_naming_it(tmp_path: Path) -> None:
    store = open_files(tmp_path)
    store.save_work_item(WATCHED)
    path = tmp_path / FILE
    path.write_text(path.read_text("utf-8").replace('impact = "two hours"\n', ""), "utf-8")
    with pytest.raises(WorkItemFileError, match=r"R-0001\.toml holds no Risk"):
        store.load_work_item(make_risk_id(1))
