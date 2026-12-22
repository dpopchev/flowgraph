"""The criterion tables of the file of a work item, one for each form its kind takes."""

from typing import Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, Field

from flowgraph.criterion import Reply


class CriterionFile(BaseModel):
    """The criterion table of a work item file: its Given / When / Then."""

    model_config = ConfigDict(extra="forbid")

    given: str
    when: str
    then: str


class InvariantsFile(BaseModel):
    """The criterion table of the file of a Story whose Then is stated as invariants: its Given,
    its When and its invariants, a key no other table holds; the key rules is still read."""

    model_config = ConfigDict(extra="forbid")

    given: str
    when: str
    invariants: list[str] = Field(validation_alias=AliasChoices("invariants", "rules"))


class CaseFile(BaseModel):
    """One table of the cases of a Story: an input and its output."""

    model_config = ConfigDict(extra="forbid")

    input: str
    output: str


class CasesFile(BaseModel):
    """The criterion table of the file of a Story whose Then is stated as cases: its Given, its
    When and its cases, a key no other table holds."""

    model_config = ConfigDict(extra="forbid")

    given: str
    when: str
    cases: list[CaseFile]


class DefectFile(BaseModel):
    """The criterion table of the file of a Bug: what is observed and what is expected."""

    model_config = ConfigDict(extra="forbid")

    observed: str
    expected: str


class ReproducedFile(BaseModel):
    """The criterion table of the file of a Bug filed with its steps: what is observed and
    expected, its steps and what it was seen on."""

    model_config = ConfigDict(extra="forbid")

    observed: str
    expected: str
    steps: str
    seen_on: str


class FailingFile(BaseModel):
    """The criterion table of the file of a Bug filed with the id of a failing test: what is
    observed and expected, its test and what it was seen on."""

    model_config = ConfigDict(extra="forbid")

    observed: str
    expected: str
    test: str
    seen_on: str


class HypothesisFile(BaseModel):
    """The criterion table of the file of a Spike not yet completed: its hypothesis."""

    model_config = ConfigDict(extra="forbid")

    hypothesis: str


class AnswerFile(BaseModel):
    """The criterion table of the file of a completed Spike: its hypothesis, decision and answer.

    A file of a Spike completed before the answer was taken holds none.
    """

    model_config = ConfigDict(extra="forbid")

    hypothesis: str
    decision: str
    answer: Reply | None = None


class ComparisonFile(BaseModel):
    """The criterion table of the file of a Spike stated as a comparison, not yet completed: its
    options and its measures, keys no other table holds."""

    model_config = ConfigDict(extra="forbid")

    options: list[str]
    measures: list[str]


class ChosenFile(BaseModel):
    """The criterion table of the file of a completed Spike stated as a comparison: its options,
    its measures, its decision and the answer, the word given."""

    model_config = ConfigDict(extra="forbid")

    options: list[str]
    measures: list[str]
    decision: str
    answer: str


class HazardFile(BaseModel):
    """The criterion table of the file of a Risk: its trigger, its impact and, where it has one,
    its response, keys no other table holds."""

    model_config = ConfigDict(extra="forbid")

    trigger: str
    impact: str
    response: str | None = None


class AnsweredHazardFile(BaseModel):
    """The criterion table of the file of a completed Risk: its trigger, its impact, its response
    where it has one, its decision and its answer, one of the four words a Risk is closed with."""

    model_config = ConfigDict(extra="forbid")

    trigger: str
    impact: str
    response: str | None = None
    decision: str
    answer: Literal["resolved", "mitigated", "accepted", "occurred"]


# The criterion table of a work item file, in the form its kind takes.
AnyCriterionFile = (
    CriterionFile
    | InvariantsFile
    | CasesFile
    | DefectFile
    | ReproducedFile
    | FailingFile
    | HypothesisFile
    | AnswerFile
    | ComparisonFile
    | ChosenFile
    | HazardFile
    | AnsweredHazardFile
)
