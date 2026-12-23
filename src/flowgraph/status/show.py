"""The text fgraph writes for one item whole: a work item with its Tasks, or a Feature."""

from collections.abc import Iterable, Sequence
from datetime import UTC, tzinfo

from flowgraph.criterion import CriterionPart
from flowgraph.feature import CriterionRow, FeatureDetail, criteria_rows
from flowgraph.knowledge import KnowledgeRow, line_text, superseded_text, zoned_day
from flowgraph.status.buckets import BUCKETS
from flowgraph.status.field import field_line
from flowgraph.status.risks import risks_with_buckets_text
from flowgraph.status.show_task import task_rows
from flowgraph.story import StoryDetail, StoryRow
from flowgraph.upkeep import UpkeepDetail, UpkeepRow
from flowgraph.work_item import ProgressRow, WorkItemRow
from flowgraph.work_item.views import criterion_stated


def _knowledge_lines(item: str, knowledge: Sequence[KnowledgeRow], zone: tzinfo = UTC) -> list[str]:
    """The knowledge lines of the item under their heading, each with its kind, date, ref, text.

    A line lists its mark, when it has one, before its terms; a superseded line ends with the
    refs of the lines that supersede it.

    There is no heading without a line.
    """
    if not knowledge:
        return []
    return [
        f"Knowledge ({len(knowledge)})\n",
        *(
            f"  {line_text(item, place, line, zone)}{superseded_text(line.superseded_by)}\n"
            for place, line in enumerate(knowledge, 1)
        ),
    ]


def _held_in_line(text: str, knowledge: Sequence[KnowledgeRow]) -> bool:
    """True when a decision line of the item holds that text, as its own or with its answer after.

    A line of a Spike's decision reads the decision and then its answer, a line of a removal the
    reason alone; an empty text is held by no line.
    """
    if not text:
        return False
    return any(
        row.kind == "decision" and (row.text == text or row.text.startswith(f"{text} (answer "))
        for row in knowledge
    )


def _progress_lines(progress: Sequence[ProgressRow], zone: tzinfo = UTC) -> list[str]:
    """The progress lines of the work item itself under their heading, each with its date.

    The lines of a Task are listed under that Task; there is no heading without a line.
    """
    own = [line for line in progress if line.task == ""]
    if not own:
        return []
    return [
        f"Progress ({len(own)})\n",
        *(f"  {zoned_day(line.noted, zone)}  {line.text}\n" for line in own),
    ]


def _criteria_lines(criteria: Sequence[CriterionRow]) -> list[str]:
    """The criteria under their heading: as their text alone, or met k of n with their work items.

    The met form is used once a work item names a criterion; each line of it reads the number,
    met or not met, the text and the ids of the work items that realize it, when there are any.
    """
    if not any(row.realized_by for row in criteria):
        return [f"Criteria ({len(criteria)})\n", *(f"  {row.text}\n" for row in criteria)]
    met = sum(row.met for row in criteria)
    lines = [f"Criteria ({len(criteria)}), met {met} of {len(criteria)}\n"]
    for row in criteria:
        mark = "met" if row.met else "not met"
        by = f"  {', '.join(row.realized_by)}" if row.realized_by else ""
        lines.append(f"  {row.number}  {mark:<7}  {row.text}{by}\n")
    return lines


def feature_text(
    detail: FeatureDetail,
    rows: Iterable[StoryRow | UpkeepRow],
    bucket: str,
    zone: tzinfo = UTC,
    risks: Sequence[WorkItemRow] = (),
) -> str:
    """The Feature with its bucket, its criteria, then its work items with their buckets.

    The Risks under it, neither completed nor removed, follow the work items in the block
    `Risks (n)`, each with its bucket; there is no block for none.

    The bucket of a Feature is read from its state and its work items, so it is given; a
    commit and a description are listed only when there is one. A blocked Feature is listed in
    its bucket as blocked, with its reason and what it waits on; a removed one with its reason.
    Its criteria are listed as met k of n once a work item names one, each with the work items
    that realize it; met is a completed one, and a removed one is not counted. The days of its
    knowledge lines are in the zone. The external name of its counterpart in the tracker follows
    its bucket, only when it has one.
    """
    listed = list(rows)
    committed = [f"  commit       {detail.commit}\n"] if detail.commit else []
    described = [field_line("description", detail.description)] if detail.description else []
    reason = [f"  reason       {detail.reason}\n"] if detail.reason else []
    about = [f"  about        {', '.join(detail.about)}\n"] if detail.about else []
    waited = [f"  waiting on   {detail.waiting_on}\n"] if detail.waiting_on else []
    named = [] if detail.external_name is None else [f"  external name {detail.external_name}\n"]
    lines = [
        f"{detail.id}  {detail.title}\n",
        f"  bucket       {bucket}{', blocked' if detail.waiting_on else ''}\n",
        *named,
        *reason,
        *waited,
        *committed,
        *described,
        *about,
        *_criteria_lines(criteria_rows(detail.criteria, listed)),
        f"Work items ({len(listed)})\n",
    ]
    for row in listed:
        held_in = next(name for name, states in BUCKETS if row.state in states)
        lines.append(f"  {row.id}  {row.title}  {held_in}\n")
    lines.append(risks_with_buckets_text(risks))
    return "".join([*lines, *_knowledge_lines(detail.id, detail.knowledge, zone)])


def show_text(detail: StoryDetail | UpkeepDetail, zone: tzinfo = UTC) -> str:
    """The work item with its bucket and its criterion, then its Tasks, one fact per line.

    The criterion is listed by the parts its kind states: a Given / When / Then, what is
    observed and expected, or a hypothesis with, once it is answered, its decision under it,
    unless a knowledge line of the item holds that decision: then the line alone shows it.
    A parent, the criterion of it that it realizes by its place and its text, or the words none
    of the criteria of the parent when it has none there, the work items it depends on each with
    its bucket, the work item it was filed
    during, the work items filed during it, the work items it supersedes, the completed one it
    amends, the work items that amend it, a description, an agent, a commit, the answer of its
    closing with its day and the text the run printed, the work item that supersedes a removed
    one is listed only when there is one, the reason of a removal only when there is one and
    no knowledge line of the item holds it, the bucket of a Task only once it has left
    Backlog. A blocked work item or Task is listed in InProgress as blocked, with its reason
    and what it waits on; a removed Task in Removed with its reason.
    The knowledge lines follow, in the order
    noted, each with its kind, its date, its ref and its text, then its mark and the terms it is
    about; a superseded line ends with the refs of the lines that supersede it; there is no
    heading without one.
    The progress lines of a Task follow its description, those of the work item follow the
    knowledge lines under Progress (n), each with its day and its text, in the order noted;
    there is no heading without one.
    The terms the item is about are listed after its description, only when there are some, and
    its complexity after them, only when it has one. Every day is in the zone. The external name
    of its counterpart in the tracker follows its bucket, only when it has one.
    """
    bucket = next(name for name, states in BUCKETS if detail.state in states)
    under = [f"  parent       {detail.parent}\n"] if detail.parent else []
    realized = detail.realized or f"none of the criteria of {detail.parent}"
    realizes = (
        [] if detail.realizes is None else [f"  realizes     {detail.realizes}  {realized}\n"]
    )
    waits = ", ".join(f"{each.id} ({each.bucket})" for each in detail.depends_on)
    depends = [f"  depends on   {waits}\n"] if waits else []
    during = [f"  filed during {detail.filed_during}\n"] if detail.filed_during else []
    here = ", ".join(detail.filed_here)
    filed_here = [f"  filed here   {here}\n"] if here else []
    amends = [f"  amends       {detail.amends}\n"] if detail.amends else []
    amending = ", ".join(detail.amended_by)
    amended = [f"  amended by   {amending}\n"] if amending else []
    handed = [f"  agent        {detail.agent}\n"] if detail.agent else []
    committed = [f"  commit       {detail.commit}\n"] if detail.commit else []
    answer = detail.verified
    day = None if answer is None else zoned_day(answer.on, zone)
    verified = [] if answer is None else [f"  verified     {answer.answer}  {day}  {answer.text}\n"]
    reason_kept = _held_in_line(detail.reason, detail.knowledge)
    removed = [f"  reason       {detail.reason}\n"] if detail.reason and not reason_kept else []
    waited = [f"  waiting on   {detail.waiting_on}\n"] if detail.waiting_on else []
    superseded = [f"  superseded by {detail.superseded_by}\n"] if detail.superseded_by else []
    supersedes = ", ".join(detail.supersedes)
    supersede = [f"  supersedes   {supersedes}\n"] if supersedes else []
    described = [field_line("description", detail.description)] if detail.description else []
    about = [f"  about        {', '.join(detail.about)}\n"] if detail.about else []
    rated = [f"  complexity   {detail.complexity}\n"] if detail.complexity else []
    kept = _held_in_line(detail.decision, detail.knowledge)
    stated = {
        part.replace("_", " "): text
        for part, text in criterion_stated(detail).items()
        if not (part == CriterionPart.DECISION and kept)
    }
    named = [] if detail.external_name is None else [f"  external name {detail.external_name}\n"]
    lines = [
        f"{detail.id}  {detail.title}\n",
        f"  bucket       {bucket}{', blocked' if detail.waiting_on else ''}\n",
        *named,
        *under,
        *realizes,
        *depends,
        *during,
        *filed_here,
        *supersede,
        *amends,
        *amended,
        *handed,
        *committed,
        *verified,
        *superseded,
        *removed,
        *waited,
        *described,
        *about,
        *rated,
        *(field_line(part, text) for part, text in stated.items() if text),
        *(
            field_line(f"invariant {n}", invariant)
            for n, invariant in enumerate(detail.invariants or [], start=1)
        ),
        *(
            field_line(f"case {n}", f"{each.input} => {each.output}")
            for n, each in enumerate(detail.cases or [], start=1)
        ),
        *(field_line(f"option {n}", each) for n, each in enumerate(detail.options or [], 1)),
        *(field_line(f"measure {n}", each) for n, each in enumerate(detail.measures or [], 1)),
        f"Tasks ({len(detail.tasks)})\n",
    ]
    for task in detail.tasks:
        lines.append(f"  {task.id}  {task.title}\n")
        lines.extend(
            field_line(label, value, width=17, indent=4)
            for label, value in task_rows(task, detail.progress, zone)
        )
    return "".join(
        [
            *lines,
            *_knowledge_lines(detail.id, detail.knowledge, zone),
            *_progress_lines(detail.progress, zone),
        ]
    )
