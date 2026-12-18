"""The limits of work in progress of a record: `[limits]` of config.toml.

`limits.started` is the most work items in the state started at once, a blocked one not counted,
read with the development on or off: 3 left out where development.parallel is not set, else no
limit from this key, and `all` lifts it. `limits.agent` is the most work items in progress,
started or blocked, one agent holds, one number for every agent; it has no default: a key left
out is no limit, a value and never a missing number.
"""

from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic_core import PydanticCustomError

from flowgraph.record.layers import UNLIMITED, Limit, Parallel

# The key that limits the work items started at once, as a refusal names it.
LIMITS_STARTED = "limits.started"

# The key that limits the work items in progress one agent holds, as a refusal names it.
LIMITS_AGENT = "limits.agent"

# The word of no limit, and the most started at once where the key is left out.
ALL = "all"
DEFAULT_STARTED = 3


class LimitsTable(BaseModel):
    """What `[limits]` holds; `started` left out is 3 and `agent` left out is no limit.

    Its own strict, closed model: this module cannot import `flowgraph.record.config`, which
    imports it. `started` takes a whole number of 1 or more or the text all.
    """

    model_config = ConfigDict(extra="forbid", strict=True)

    started: int | str = DEFAULT_STARTED
    agent: int | None = Field(default=None, ge=1)

    @field_validator("started", mode="plain")
    @classmethod
    def _checked(cls, value: object) -> int | str:
        if value == ALL and isinstance(value, str):
            return ALL
        if isinstance(value, int) and not isinstance(value, bool) and value >= 1:
            return value
        raise PydanticCustomError("limits_started", "it takes a whole number of 1 or more, or all")


@dataclass(frozen=True)
class Limits:
    """The two limits: each a Limit, so no limit is a value and never a missing number."""

    started: Limit
    agent: Limit


def make_limits(table: LimitsTable, parallel: Limit) -> Limits:
    """The limits the table holds, given the development.parallel in effect.

    `started` left out is no limit where that parallel is set, 3 where it is not; written, it is
    what the file says, 3 included.
    """
    left_out = "started" not in table.model_fields_set
    if left_out and isinstance(parallel, Parallel):
        started = UNLIMITED
    else:
        started = UNLIMITED if table.started == ALL else Parallel(int(table.started))
    return Limits(started, UNLIMITED if table.agent is None else Parallel(table.agent))
