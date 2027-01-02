"""What a release reads of the record: the work items completed since the last tag, and its plan.

A work item is completed since the last tag unless that tag holds it: by the commit it names,
which the tag holds when it is on that commit or after it, so a work item landed just before the
tag is held by it; a work item that names no commit, as one completed with the development off,
or a commit git does not know, is held when it was completed by the time the tag was made. The
plan is what a release with no flag that tags says: the version, why and the flags that tag it.

A Story an earlier release let through is a completed one the last tag holds, with no answer of
`fgraph verify`, whose When opens with the command that tags: the plan and the run that tags name
it, with the command that keeps its answer, and it holds no release.
"""

import re
from collections.abc import Iterator

from flowgraph.criterion import Hazard, Hypothesis
from flowgraph.development.commit import ReleaseSteps, Said
from flowgraph.development.version import MINOR_KINDS, Bump, Version, is_released, version_text
from flowgraph.store.store import HELD_KINDS, Store
from flowgraph.story.model import STORY
from flowgraph.task import StateName
from flowgraph.work_item import Kind, WorkItemRow, make_work_item_id

# The flags that tag a release, as the plan says them.
FLAGS = "--yes, --patch, --minor or --version"


def completed_kinds(store: Store) -> Iterator[tuple[Kind, WorkItemRow]]:
    """The kind and the row of each completed work item of the record."""
    for kind in HELD_KINDS:
        for row in store.find_work_item_rows(kind):
            if row.state == StateName.COMPLETED and row.completed is not None:
                yield kind, row


def completed_since(
    store: Store, last: Version | None, steps: ReleaseSteps
) -> list[tuple[Kind, WorkItemRow]]:
    """The kind and the row of the work items completed since the last tag; all without one."""
    completed = list(completed_kinds(store))
    if last is None:
        return completed
    tag = version_text(last)
    tagged = steps.tagged_at(tag)
    return [
        (kind, row)
        for kind, row in completed
        if row.completed is not None
        if not is_released(
            steps.holds_commit(tag, row.commit) if row.commit else None, row.completed, tagged
        )
    ]


def kinds_since(store: Store, last: Version | None, steps: ReleaseSteps) -> list[Kind]:
    """The kinds of the work items completed since the last tag; every completed one without it."""
    return [kind for kind, _ in completed_since(store, last, steps)]


def unverified_ids(
    since: list[tuple[Kind, WorkItemRow]], excused: list[str] | None = None
) -> list[str]:
    """The ids of the work items that take an answer of their closing and hold none, as read,
    those of `excused` left out."""
    return [
        row.id
        for kind, row in since
        if not {Hypothesis, Hazard} & set(kind.takes)
        and not row.verified
        and row.id not in (excused or [])
    ]


def not_verified(ids: list[str], last: Version | None) -> str:
    """What a release says while work items completed since the last tag hold no answer."""
    since = "" if last is None else f" since {version_text(last)}"
    return f"{', '.join(ids)} not verified{since}: no release -- run fgraph verify on each first"


def nothing_since(last: Version | None, steps: ReleaseSteps) -> str:
    """What a release says with nothing completed since the last tag: the tag named as released
    already when main holds no commit since it."""
    if last is None:
        return "nothing is completed: no release -- complete a work item first"
    tag = version_text(last)
    if steps.commits_since(tag) == 0:
        return f"main is already released as {tag}: nothing is completed since"
    return f"nothing is completed since {tag}: no release -- complete a work item first"


# What a When opens with when its Story is a release: the command alone, with or without `runs`,
# or the command with --yes, --patch, --minor or --version X, whatever words follow.
RELEASE_WHEN = re.compile(
    r"fgraph release(?:(?: runs)?$| (?:--yes|--patch|--minor|--version \S+)(?:$|\s))"
)


def release_stories(since: list[tuple[Kind, WorkItemRow]], store: Store) -> list[str]:
    """The ids of the Stories holding no answer whose When opens with the command that tags."""
    return [
        row.id
        for kind, row in since
        if kind == STORY
        and not row.verified
        and RELEASE_WHEN.match(
            store.find_work_item_detail(make_work_item_id(kind, int(row.id[2:]))).when.strip()
        )
    ]


def verified_by_release(ids: list[str], tag: str) -> str:
    """What a release that tagged says of each such Story: the run is its answer, and the command
    that keeps it."""
    return "".join(
        f"{item} is verified on the run of {tag}: keep the answer with "
        f"fgraph verify {item} --yes TEXT or --no TEXT\n"
        for item in ids
    )


def earlier_said(store: Store, since: list[tuple[Kind, WorkItemRow]]) -> str:
    """The line of each Story an earlier release let through that still holds no answer: a
    completed Story the last tag holds, whose When opens with the command that tags. Another line
    than that of a Story completed since the tag; it holds no "is verified", and holds no release.
    """
    here = {row.id for _, row in since}
    earlier = [(kind, row) for kind, row in completed_kinds(store) if row.id not in here]
    titles = {row.id: row.title for _, row in earlier}
    return "".join(
        f"{item} {titles[item]} was let through by an earlier release with no answer: "
        f"keep the answer with fgraph verify {item} --yes TEXT or --no TEXT\n"
        for item in sorted(release_stories(earlier, store))
    )


def plural(noun: str) -> str:
    """The plural of a kind's noun: a noun ending in y takes ies, any other takes s."""
    return noun[:-1] + "ies" if noun.endswith("y") else noun + "s"


def kinds_said(since: list[tuple[Kind, WorkItemRow]], bump: Bump) -> str:
    """The items that raise the bump, by kind: `S-0001 is a Story; B-0001, B-0002 are Bugs`."""
    raising = [(kind, row.id) for kind, row in since if bump is Bump.PATCH or kind in MINOR_KINDS]
    groups = []
    for kind in dict.fromkeys(kind for kind, _ in raising):
        ids = [item for each, item in raising if each == kind]
        verb = f"is {kind.article} {kind.noun}" if len(ids) == 1 else f"are {plural(kind.noun)}"
        groups.append(f"{', '.join(ids)} {verb}")
    return "; ".join(groups)


def plan(
    tag: str,
    bump: Bump,
    since: list[tuple[Kind, WorkItemRow]],
    held: bool = False,
    earlier: str = "",
) -> Said:
    """What a release with no flag that tags says: the version, why, and the flags that tag it,
    each with --approved where the developer approves a release (held), since it is refused
    without it, then the lines of the Stories an earlier release let through (earlier_said)."""
    why = f"{bump.value}: {kinds_said(since, bump)}"
    approved = ", each with --approved" if held else ""
    return Said(f"next {tag} ({why}); tag with {FLAGS}{approved}\n{earlier}")
