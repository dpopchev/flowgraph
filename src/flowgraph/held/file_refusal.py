"""A file of the record the validator refuses is said in one line in the words of fgraph.

The first error alone, its key dotted, the state of a file whose model is chosen by its state line
named, never the lines of the validator nor its link (S-0109). Where a validator tries several
tables for one key, the table the file fits best is the one said (B-0254).
"""

import json
from collections.abc import Sequence

from pydantic import ValidationError
from pydantic_core import ErrorDetails

from flowgraph.criterion import CriterionPart


def _listed(expected: str) -> str:
    """The tags pydantic lists, written without their quotes and joined by `or` before the last."""
    tags = [tag.strip().strip("'") for tag in expected.split(",")]
    return tags[0] if len(tags) == 1 else f"{', '.join(tags[:-1])} or {tags[-1]}"


def _fitted(errors: Sequence[ErrorDetails]) -> ErrorDetails:
    """The first error of the table, among those the validator tried, the file has fewest errors in.

    A union of tables reports the errors of each table in turn, so the first error is that of the
    first table whatever the file is. Only sibling tables, each named by a key, are compared; the
    errors of a list or of a model with no name are left as they come.
    """
    tables: dict[tuple, list[ErrorDetails]] = {}
    for each in errors:
        tables.setdefault(tuple(each["loc"][:-1]), []).append(each)
    keys = list(tables)
    named = all(key and isinstance(key[-1], str) for key in keys)
    siblings = len({key[:-1] for key in keys}) == 1 and len({len(key) for key in keys}) == 1
    if len(keys) < 2 or not named or not siblings:
        return errors[0]
    return min(tables.values(), key=len)[0]


def file_refusal(error: ValidationError, *, tagged: bool = False) -> str:
    """The first error of a refused file in one line; tagged when its model is chosen by state."""
    first = _fitted(error.errors())
    loc = [str(part) for part in first["loc"]]
    where = f"the state {loc.pop(0)}" if tagged and loc else "the file"
    kind = first["type"]
    if kind in ("union_tag_not_found", "union_tag_invalid"):
        ctx = first.get("ctx", {})
        key = ".".join([*loc, str(ctx.get("discriminator", "state")).strip("'")])
        if kind == "union_tag_not_found":
            return f"{key} is missing"
        return f"{key} is {json.dumps(ctx['tag'])}: it takes {_listed(ctx['expected_tags'])}"
    key = ".".join(loc)
    if kind == "extra_forbidden":
        return f"{key} is no key of {where}"
    if kind == "missing":
        return f"{key} is missing, which {where} takes"
    if kind == "enum" and loc[-1:] == [CriterionPart.ANSWER]:
        listed = str(first.get("ctx", {})["expected"]).replace("'", "")
        return f"the answer {first['input']} is none of {listed}"
    return f"{key} is {json.dumps(first['input'], default=str)} in {where}: {first['msg']}"
