"""The detail of a work item, and the ids of its Tasks, read from its file in the record.

Both read through the validated file of flowgraph.work_item.file and hold no more than a view of it.
"""

import tomllib
from pathlib import Path

from flowgraph.held import task_row
from flowgraph.held.criterion_file import AnyCriterionFile, CasesFile
from flowgraph.knowledge import KnowledgeRow
from flowgraph.record.parse_memo import Parse
from flowgraph.work_item.external_name import held_external_name_or_none
from flowgraph.work_item.file import files_of, held_path, read_named
from flowgraph.work_item.held_file import (
    agent_held,
    block_held,
    commit_held,
    reason_held,
    superseded_held,
    verified_held,
)
from flowgraph.work_item.id import Kind, WorkItemId
from flowgraph.work_item.progress import ProgressRow
from flowgraph.work_item.views import CaseRow, DependsRow, VerifiedRow, WorkItemDetail


def _case_rows(criterion: AnyCriterionFile) -> list[CaseRow] | None:
    """The cases of a criterion table of cases as rows, none for every other table."""
    if isinstance(criterion, CasesFile):
        return [CaseRow(each.input, each.output) for each in criterion.cases]
    return None


def read_work_item_detail(
    record: Path, item_id: WorkItemId, parse: Parse = tomllib.loads
) -> WorkItemDetail:
    """Adapter: the work item of that id in the record, with its Tasks, as plain data.

    Raises WorkItemNotFoundError when the record holds no such item and WorkItemFileError when
    its file does not hold one or holds another id than its name.
    """
    held = read_named(held_path(record, item_id), item_id.kind, parse)
    answer = verified_held(held)
    block_reason, waiting_on = block_held(held)
    return WorkItemDetail(
        id=held.id,
        title=held.title,
        state=held.state,
        description=held.description,
        tasks=[task_row(task) for task in held.tasks],
        commit=commit_held(held),
        agent=agent_held(held),
        reason=block_reason or reason_held(held),
        waiting_on=waiting_on,
        parent=held.parent,
        realizes=held.realizes,
        complexity=held.complexity or "",
        knowledge=[
            KnowledgeRow(
                line.kind,
                line.noted,
                line.text,
                line.about,
                line.governs,
                line.mark or "",
                line.supersedes,
                side=line.side or "",
            )
            for line in held.knowledge
        ],
        about=held.about,
        depends_on=[DependsRow(each) for each in held.depends_on],
        filed_during=held.filed_during,
        superseded_by=superseded_held(held),
        amends=held.amends,
        verified=None
        if answer is None
        else VerifiedRow(answer.answer.value, answer.text, answer.on),
        progress=[ProgressRow(line.noted, line.text, line.task) for line in held.progress],
        external_name=held_external_name_or_none(held.external_name),
        **held.criterion.model_dump(exclude={"cases"}),
        cases=_case_rows(held.criterion),
    )


def read_task_ids(record: Path, kind: Kind, parse: Parse = tomllib.loads) -> list[str]:
    """Adapter: the ids of every Task of the work items of that kind in the record, in no order.

    Raises WorkItemFileError naming the first file of the kind that does not hold one, or whose
    id is not its name.
    """
    return [task.id for held in files_of(record, kind, parse) for task in held.tasks]
