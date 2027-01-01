"""The configuration shown: every key, dotted, with its value as the file writes it."""

import pytest

from flowgraph.across.record_setting import show_config
from flowgraph.record import make_config

pytestmark = pytest.mark.view

EVERY_KEY = (
    "[git]\ncommit = true\n"
    '[development]\nenabled = true\nparallel = 2\nmerge = "squash"\ngate = "make check"\n'
    'driver = "agent"\nmode = "branch"\nbranch_max = "1d"\napprover = "developer"\n'
    'test_paths = "tests/, spec/"\n'
    'shared_paths = "CHANGELOG.md, notes/"\n'
    'lint = "ruff check"\n'
    '[about]\nregions = "handbook, lib/"\nexclude = "lib/shop/, notes.md"\n'
    '[delivery]\npush = true\ntag = "feature-close"\n'
    '[archive]\nboard = ".board"\n'
    "[limits]\nstarted = 2\nagent = 1\n"
    '[status]\nbacklog = 3\nin-progress = 2\ncompleted = "all"\nremoved = 1\n'
    '[watch]\nbuckets = "completed, backlog"\n'
)
# The line of the gate among the keys listed.
GATE_LINE = 4


def test_a_configuration_without_a_key_written_lists_every_key_at_its_default() -> None:
    assert show_config(make_config("")) == (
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
        "tracker.team = none\n"
    )


def test_a_configuration_with_every_key_written_lists_each_as_the_file_writes_it() -> None:
    assert show_config(make_config(EVERY_KEY)) == (
        "git.commit = true\n"
        "development.enabled = true\n"
        "development.parallel = 2\n"
        'development.merge = "squash"\n'
        'development.gate = "make check"\n'
        'development.driver = "agent"\n'
        'development.mode = "branch"\n'
        'development.branch_max = "1d"\n'
        'development.approver = "developer"\n'
        'development.test_paths = "tests/, spec/"\n'
        'development.shared_paths = "CHANGELOG.md, notes/"\n'
        'development.lint = "ruff check"\n'
        'about.regions = "handbook, lib"\n'
        'about.exclude = "lib/shop, notes.md"\n'
        "delivery.push = true\n"
        'delivery.tag = "feature-close"\n'
        "delivery.bump = none\n"
        "delivery.install = none\n"
        'delivery.install_at = "landing-and-release"\n'
        'delivery.main = "push"\n'
        'delivery.approver = "agent"\n'
        "limits.started = 2\n"
        "limits.agent = 1\n"
        'archive.board = ".board"\n'
        "status.backlog = 3\n"
        "status.in-progress = 2\n"
        'status.completed = "all"\n'
        "status.removed = 1\n"
        "status.risks = 5\n"
        "status.inbox = 5\n"
        "status.outside = 5\n"
        'watch.buckets = "backlog, completed"\n'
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
        "tracker.team = none\n"
    )


def test_a_gate_named_none_is_listed_as_a_text_apart_from_no_gate() -> None:
    shown = show_config(make_config('[development]\ngate = "none"\n'))
    assert shown.splitlines()[GATE_LINE] == 'development.gate = "none"'


def test_the_commits_turned_off_are_listed_as_false() -> None:
    assert show_config(make_config("[git]\ncommit = false\n")).splitlines()[0] == (
        "git.commit = false"
    )
