"""The parts of a criterion, each the word a file and a view name it by, held once here.

This module imports nothing of flowgraph, so every package reads it without a cycle between them.
"""

from enum import StrEnum


class CriterionPart(StrEnum):
    """The parts a criterion of a work item states, in the order `fgraph show` prints them, then
    the options, the measures, the invariants and the cases that a view holds apart.

    The form a work item states takes some of them: a Scenario its given, when and then; a
    Defect its observed and expected; a Spike its hypothesis, or its options and measures; a
    Risk its trigger, impact and response. The decision and the answer are those of an answered
    Spike or Risk.
    """

    GIVEN = "given"
    WHEN = "when"
    THEN = "then"
    OBSERVED = "observed"
    EXPECTED = "expected"
    STEPS = "steps"
    TEST = "test"
    SEEN_ON = "seen_on"
    HYPOTHESIS = "hypothesis"
    DECISION = "decision"
    ANSWER = "answer"
    TRIGGER = "trigger"
    IMPACT = "impact"
    RESPONSE = "response"
    OPTIONS = "options"
    MEASURES = "measures"
    INVARIANTS = "invariants"
    CASES = "cases"
