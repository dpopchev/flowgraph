"""The six steps of done of a completed work item: each yes, no or off from its facts."""

from dataclasses import replace

import pytest

from flowgraph.status.done import Answer, DoneFacts, Step, done_steps, done_text

pytestmark = pytest.mark.view

DONE = DoneFacts(
    commit="3e9ae5c1f0",
    on_main=True,
    tasks_completed=3,
    tasks_open=0,
    verified=True,
    takes_answer=True,
    gate="make check",
    branch_mode=True,
    tag="v0.1.0",
    push_on=True,
    on_remote=True,
    install_on=True,
    install_noted=True,
)


def answers(facts: DoneFacts) -> dict[Step, tuple[Answer, str | None]]:
    """The answer and the detail of each step, by step."""
    return {each.step: (each.answer, each.detail) for each in done_steps(facts)}


def test_the_steps_come_in_a_fixed_order() -> None:
    assert [each.step for each in done_steps(DONE)] == list(Step)


def test_merged_is_yes_with_the_short_commit() -> None:
    assert answers(DONE)[Step.MERGED] == (Answer.YES, "3e9ae5c")


def test_merged_is_no_when_main_does_not_hold_the_commit() -> None:
    assert answers(replace(DONE, on_main=False))[Step.MERGED] == (Answer.NO, None)


def test_tests_is_off_with_no_gate() -> None:
    assert answers(replace(DONE, gate=""))[Step.TESTS] == (Answer.OFF, None)


def test_tests_is_yes_with_the_gate_in_branch_mode() -> None:
    assert answers(DONE)[Step.TESTS] == (Answer.YES, "make check")


def test_tests_is_no_in_trunk_mode() -> None:
    assert answers(replace(DONE, branch_mode=False))[Step.TESTS] == (Answer.NO, "trunk mode")


def test_record_is_yes_when_every_task_is_done_and_verified() -> None:
    assert answers(DONE)[Step.RECORD] == (Answer.YES, "3 completed, 0 open, verified yes")


def test_record_is_no_with_an_open_task() -> None:
    got = answers(replace(DONE, tasks_open=1))[Step.RECORD]
    assert got == (Answer.NO, "3 completed, 1 open, verified yes")


def test_record_is_no_with_no_completed_task() -> None:
    assert answers(replace(DONE, tasks_completed=0))[Step.RECORD][0] == Answer.NO


def test_record_is_no_when_verify_is_not_yes() -> None:
    got = answers(replace(DONE, verified=False))[Step.RECORD]
    assert got == (Answer.NO, "3 completed, 0 open, verified no")


def test_record_of_a_spike_takes_no_answer() -> None:
    got = answers(replace(DONE, verified=False, takes_answer=False))[Step.RECORD]
    assert got == (Answer.YES, "3 completed, 0 open, verified none")


def test_tagged_is_yes_with_the_first_tag() -> None:
    assert answers(DONE)[Step.TAGGED] == (Answer.YES, "v0.1.0")


def test_tagged_is_no_with_no_tag() -> None:
    assert answers(replace(DONE, tag=None))[Step.TAGGED] == (Answer.NO, None)


def test_pushed_is_off_when_the_push_is_off() -> None:
    assert answers(replace(DONE, push_on=False))[Step.PUSHED] == (Answer.OFF, None)


def test_pushed_is_yes_when_the_remote_holds_the_commit() -> None:
    assert answers(DONE)[Step.PUSHED] == (Answer.YES, None)


def test_pushed_is_no_when_the_remote_does_not_hold_the_commit() -> None:
    assert answers(replace(DONE, on_remote=False))[Step.PUSHED] == (Answer.NO, None)


def test_installed_is_off_with_no_install() -> None:
    assert answers(replace(DONE, install_on=False))[Step.INSTALLED] == (Answer.OFF, None)


def test_installed_is_yes_with_its_progress_line() -> None:
    assert answers(DONE)[Step.INSTALLED] == (Answer.YES, None)


def test_installed_is_no_without_its_progress_line() -> None:
    assert answers(replace(DONE, install_noted=False))[Step.INSTALLED] == (Answer.NO, None)


def test_the_text_lists_one_line_per_step_under_done() -> None:
    off = replace(DONE, install_on=False)
    assert done_text(done_steps(off)) == (
        "Done\n"
        "  merged     yes  3e9ae5c\n"
        "  tests      yes  make check\n"
        "  record     yes  3 completed, 0 open, verified yes\n"
        "  tagged     yes  v0.1.0\n"
        "  pushed     yes\n"
        "  installed  off\n"
    )
