"""The criterion of the configuration set through fgraph: `fgraph config set`, then `config show`.

The record holds no `config.toml`. Run end to end on a record in a temporary directory, through
the file adapters of the package.
"""

import tomllib
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Effects, Outcome, fgraph

pytestmark = pytest.mark.functional

SET_ENABLED = ["config", "set", "development.enabled", "true"]
SHOW = ["config", "show"]
CONFIG = Path(".fgraph") / "config.toml"
LIMITED = "[development]\nenabled = true\nparallel = 2\n"
UNCOMMITTED = "[git]\ncommit = false\n"

CONFIGURED: Effects = {"load_config": read_config}


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """A directory whose record holds no config.toml."""
    (tmp_path / ".fgraph").mkdir()
    return tmp_path


class TestTheDevelopmentEnabledSetOnARecordWithoutAConfigFile:
    @pytest.fixture
    def enabled(self, project: Path) -> Outcome:
        return fgraph(SET_ENABLED, project, record=False, **CONFIGURED)

    def test_set_exits_with_zero(self, enabled: Outcome) -> None:
        assert enabled.status == 0

    def test_show_then_lists_development_enabled_as_true(
        self, enabled: Outcome, project: Path
    ) -> None:
        assert (
            "development.enabled = true"
            in fgraph(SHOW, project, record=False, **CONFIGURED).out.splitlines()
        )

    def test_set_says_the_key_with_its_value_and_warns_of_nothing(self, enabled: Outcome) -> None:
        assert (enabled.out, enabled.err) == ("set development.enabled = true\n", "")

    def test_the_config_file_holds_that_key_uncommented(
        self, enabled: Outcome, project: Path
    ) -> None:
        held = tomllib.loads((project / CONFIG).read_text(encoding="utf-8"))
        assert held == {"development": {"enabled": True}}


def test_show_lists_every_key_at_its_default_on_a_record_without_a_config_file(
    project: Path,
) -> None:
    assert fgraph(SHOW, project, record=False, **CONFIGURED) == Outcome(
        0,
        "git.commit = true\n"
        "development.enabled = false\n"
        "development.parallel = none\n"
        'development.merge = "merge-commit"\n'
        "development.gate = none\n"
        'development.driver = "developer"\n'
        'development.mode = "branch"\n'
        "development.branch_max = none\n"
        'development.approver = "agent"\n'
        'development.test_paths = "tests/"\n'
        'development.shared_paths = "README.md, docs/"\n'
        "development.lint = none\n"
        'about.regions = "src"\n'
        "about.exclude = none\n"
        "delivery.push = false\n"
        'delivery.tag = "none"\n'
        "delivery.bump = none\n"
        "delivery.install = none\n"
        'delivery.install_at = "landing-and-release"\n'
        'delivery.main = "push"\n'
        'delivery.approver = "agent"\n'
        "limits.started = 3\n"
        "limits.agent = none\n"
        "archive.board = none\n"
        "status.backlog = 5\n"
        'status.in-progress = "all"\n'
        "status.completed = 5\n"
        "status.removed = 5\n"
        "status.risks = 5\n"
        "status.inbox = 5\n"
        "status.outside = 5\n"
        'watch.buckets = "backlog, in-progress, completed, removed"\n'
        "time.zone = none\n"
        "tracker.name = none\n"
        'tracker.approver = "agent"\n'
        "tracker.type-feature = none\n"
        "tracker.type-story = none\n"
        "tracker.type-bug = none\n"
        "tracker.type-spike = none\n"
        "tracker.type-upkeep = none\n"
        "tracker.type-risk = none\n"
        "tracker.state-backlog = none\n"
        "tracker.state-in-progress = none\n"
        "tracker.state-completed = none\n"
        "tracker.state-removed = none\n"
        "tracker.state-backlog-also = none\n"
        "tracker.state-in-progress-also = none\n"
        "tracker.state-completed-also = none\n"
        "tracker.state-removed-also = none\n"
        "tracker.tag-feature = none\n"
        "tracker.tag-story = none\n"
        "tracker.tag-bug = none\n"
        "tracker.tag-spike = none\n"
        "tracker.tag-upkeep = none\n"
        "tracker.tag-risk = none\n"
        'tracker.tag-blocked = "blocked"\n'
        'tracker.tag-new = "fgraph"\n'
        "tracker.area = none\n"
        "tracker.iteration = none\n"
        "tracker.organization = none\n"
        "tracker.project = none\n"
        "tracker.token-file = none\n"
        'tracker.resolution-text = "ask"\n'
        "tracker.team = none\n",
        "",
    )


def test_show_writes_no_config_file(project: Path) -> None:
    fgraph(SHOW, project, record=False, **CONFIGURED)
    assert not (project / CONFIG).exists()


def test_a_set_keeps_the_other_keys_of_the_config_file(project: Path) -> None:
    (project / CONFIG).write_text(LIMITED, encoding="utf-8")
    fgraph(["config", "set", "development.gate", "make check"], project, record=False, **CONFIGURED)
    assert tomllib.loads((project / CONFIG).read_text(encoding="utf-8")) == {
        "development": {"enabled": True, "parallel": 2, "gate": "make check"}
    }


def test_a_key_is_taken_back_to_its_default_by_setting_that_default(project: Path) -> None:
    (project / CONFIG).write_text(LIMITED, encoding="utf-8")
    fgraph(["config", "set", "development.enabled", "false"], project, record=False, **CONFIGURED)
    assert fgraph(SHOW, project, record=False, **CONFIGURED).out.splitlines()[1:3] == [
        "development.enabled = false",
        "development.parallel = 2",
    ]


class TestTheGateTakenBackWithConfigUnset:
    @pytest.fixture
    def unset(self, project: Path) -> Outcome:
        (project / CONFIG).write_text(f'{LIMITED}gate = "make check"\n', encoding="utf-8")
        return fgraph(["config", "unset", "development.gate"], project, record=False, **CONFIGURED)

    def test_unset_says_the_key_is_none_and_warns_of_nothing(self, unset: Outcome) -> None:
        assert unset == Outcome(0, "unset development.gate = none\n", "")

    def test_show_then_lists_development_gate_as_none(self, unset: Outcome, project: Path) -> None:
        assert (
            "development.gate = none"
            in fgraph(SHOW, project, record=False, **CONFIGURED).out.splitlines()
        )

    def test_the_config_file_keeps_the_other_keys(self, unset: Outcome, project: Path) -> None:
        assert tomllib.loads((project / CONFIG).read_text(encoding="utf-8")) == {
            "development": {"enabled": True, "parallel": 2}
        }


def test_the_push_of_a_landing_set_is_listed_by_show_as_true(project: Path) -> None:
    fgraph(["config", "set", "delivery.push", "true"], project, record=False, **CONFIGURED)
    assert (
        "delivery.push = true" in fgraph(SHOW, project, record=False, **CONFIGURED).out.splitlines()
    )


def test_a_main_that_takes_pull_requests_alone_set_is_written_to_the_delivery_table(
    project: Path,
) -> None:
    fgraph(["config", "set", "delivery.main", "pull-request"], project, record=False, **CONFIGURED)
    held = tomllib.loads((project / CONFIG).read_text(encoding="utf-8"))
    assert held == {"delivery": {"main": "pull-request"}}


def test_the_push_of_a_landing_unset_is_back_to_false_with_no_delivery_table(
    project: Path,
) -> None:
    (project / CONFIG).write_text(f"{LIMITED}[delivery]\npush = true\n", encoding="utf-8")
    unset = fgraph(["config", "unset", "delivery.push"], project, record=False, **CONFIGURED)
    assert (unset.out, tomllib.loads((project / CONFIG).read_text(encoding="utf-8"))) == (
        "unset delivery.push = false\n",
        {"development": {"enabled": True, "parallel": 2}},
    )


def test_an_unset_of_no_key_of_the_configuration_exits_with_two_naming_it(project: Path) -> None:
    outcome = fgraph(["config", "unset", "development.gates"], project, record=False, **CONFIGURED)
    assert (outcome.status, outcome.err.splitlines()[-1]) == (
        2,
        "fgraph: error: development.gates is no key of the configuration",
    )


@pytest.mark.parametrize(
    ("content", "argv", "why"),
    [
        (
            "",
            ["config", "set", "development.enable", "true"],
            "development.enable is no key of the configuration",
        ),
        (
            "",
            ["config", "set", "development.parallel", "0"],
            "development.parallel is 0: it takes a whole number of 1 or more",
        ),
        (
            "",
            ["config", "set", "development.enabled", "yes"],
            'development.enabled is "yes": it takes true or false',
        ),
        (
            UNCOMMITTED,
            SET_ENABLED,
            "development.enabled is true while git.commit is false:"
            " the development needs the commits of the record",
        ),
        (
            "",
            ["config", "set", "delivery.main", "merge"],
            "delivery.main is \"merge\": Input should be 'push' or 'pull-request'",
        ),
    ],
    ids=["no-key", "no-count", "no-truth", "development-on-with-the-commits-off", "no-main-word"],
)
def test_a_set_the_configuration_refuses_exits_with_two_naming_the_key(
    project: Path, content: str, argv: list[str], why: str
) -> None:
    (project / CONFIG).write_text(content, encoding="utf-8")
    outcome = fgraph(argv, project, record=False, **CONFIGURED)
    assert (outcome.status, outcome.out, outcome.err.splitlines()[-1]) == (
        2,
        "",
        f"fgraph: error: {why}",
    )


def test_a_set_refused_leaves_the_config_file_as_it_was(project: Path) -> None:
    (project / CONFIG).write_text(UNCOMMITTED, encoding="utf-8")
    fgraph(SET_ENABLED, project, record=False, **CONFIGURED)
    assert (project / CONFIG).read_text(encoding="utf-8") == UNCOMMITTED


def test_a_set_refused_on_a_record_without_a_config_file_makes_none(project: Path) -> None:
    fgraph(["config", "set", "development.parallel", "0"], project, record=False, **CONFIGURED)
    assert [path.name for path in (project / ".fgraph").iterdir()] == []
