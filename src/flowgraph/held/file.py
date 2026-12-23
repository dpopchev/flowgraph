"""The file of a work item: its criterion table, and the write that reads itself back.

Its Task tables are in flowgraph.held.task_file, its knowledge tables in
flowgraph.held.knowledge_file.
"""

from collections.abc import Callable, Iterator, Mapping
from pathlib import Path
from typing import assert_never

import tomli_w

from flowgraph.criterion import (
    NO_REPLY,
    Cases,
    Commit,
    Criterion,
    CriterionPart,
    Decision,
    Evidence,
    NoCommit,
    OpenCriterion,
    criterion_compared,
    criterion_invariants,
    criterion_parts,
    make_cases,
    make_comparison,
    make_defect,
    make_failing,
    make_hazard,
    make_hypothesis,
    make_invariants,
    make_reproduced,
    make_scenario,
)
from flowgraph.held.criterion_file import (
    AnsweredHazardFile,
    AnswerFile,
    AnyCriterionFile,
    CasesFile,
    ChosenFile,
    ComparisonFile,
    CriterionFile,
    DefectFile,
    FailingFile,
    HazardFile,
    HypothesisFile,
    InvariantsFile,
    ReproducedFile,
)


def criterion_primitives(criterion: Criterion) -> dict[str, object]:
    """The criterion as the primitives its table holds: its parts, its invariants or cases, and
    its options and measures."""
    invariants = criterion_invariants(criterion)
    held: dict[str, object] = {**criterion_parts(criterion), **criterion_compared(criterion)}
    if invariants:
        held[CriterionPart.INVARIANTS] = invariants
    if isinstance(criterion, Cases):
        held[CriterionPart.CASES] = [
            {"input": each.input, "output": each.output} for each in criterion.cases
        ]
    return held


def criterion_held(held: AnyCriterionFile) -> OpenCriterion:
    """The criterion a validated table holds as its work item had it in Backlog.

    Built through its constructor; a hypothesis is held without the decision that answers it,
    which the completion of the work item adds (decision_held).
    """
    match held:
        case CriterionFile():
            return make_scenario(held.given, held.when, held.then)
        case InvariantsFile():
            return make_invariants(held.given, held.when, held.invariants)
        case CasesFile():
            return make_cases(
                held.given, held.when, [(each.input, each.output) for each in held.cases]
            )
        case DefectFile():
            return make_defect(held.observed, held.expected)
        case ReproducedFile():
            return make_reproduced(held.observed, held.expected, held.steps, held.seen_on)
        case FailingFile():
            return make_failing(held.observed, held.expected, held.test, held.seen_on)
        case HypothesisFile() | AnswerFile():
            return make_hypothesis(held.hypothesis)
        case ComparisonFile() | ChosenFile():
            return make_comparison(held.options, held.measures)
        case HazardFile() | AnsweredHazardFile():
            return make_hazard(held.trigger, held.impact, held.response)
        case _ as unreachable:
            assert_never(unreachable)


def decision_held(held: AnyCriterionFile) -> Decision | None:
    """The decision a validated criterion table holds; None for one without a decision.

    The answer of a table written before it was taken is NO_REPLY.
    """
    match held:
        case AnswerFile():
            return Decision(held.decision, NO_REPLY if held.answer is None else held.answer)
        case ChosenFile() | AnsweredHazardFile():
            return Decision(held.decision, held.answer)
        case (
            CriterionFile()
            | InvariantsFile()
            | CasesFile()
            | DefectFile()
            | ReproducedFile()
            | FailingFile()
            | HypothesisFile()
            | ComparisonFile()
            | HazardFile()
        ):
            return None
        case _ as unreachable:
            assert_never(unreachable)


def evidence_primitives(evidence: Evidence) -> dict[str, object]:
    """The evidence as the primitives a completed item holds: its commit, or no key for none."""
    match evidence:
        case Commit():
            return {"commit": evidence.sha}
        case NoCommit():
            return {}
        case _ as unreachable:
            assert_never(unreachable)


class UnwritableTextError(ValueError):
    """A text of a file of the record that UTF-8 cannot encode; the file is not written."""


def texts_of(value: object) -> Iterator[str]:
    """The texts of the primitives, the texts of their nested tables and lists included."""
    match value:
        case str():
            yield value
        case Mapping():
            for part in value.values():
                yield from texts_of(part)
        case list() | tuple():
            for part in value:
                yield from texts_of(part)
        case _:
            return


def write_checked(
    path: Path,
    primitives: Mapping[str, object],
    holds: Callable[[Path], bool],
    mismatch: Exception,
) -> None:
    """Write the primitives as the TOML file at the path, once the written file holds them.

    The file is written beside the path and replaces it only when holds says the written file
    reads back as meant. Raises mismatch otherwise; the file at the path is then as it was.
    A text UTF-8 cannot encode raises UnwritableTextError before any file is made.
    """
    for text in texts_of(primitives):
        try:
            text.encode("utf-8")
        except UnicodeEncodeError:
            raise UnwritableTextError(f"{path}: {text!a} cannot be written as UTF-8") from None
    path.parent.mkdir(parents=True, exist_ok=True)
    beside = path.with_name(f"{path.name}.tmp")
    beside.write_text(tomli_w.dumps(primitives), encoding="utf-8")
    if not holds(beside):
        beside.unlink()
        raise mismatch
    beside.replace(path)
