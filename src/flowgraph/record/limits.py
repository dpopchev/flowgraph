"""The limits of work in progress of a record: `[limits]` of config.toml.

`limits.started` is the most work items in the state started at once, a blocked one not counted,
read with the development on or off. `limits.agent` is the most work items in progress, started
or blocked, one agent holds, one number for every agent. Neither has a default: a key left out
is no limit, a value and never a missing number.
"""

from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field

from flowgraph.record.layers import UNLIMITED, Limit, Parallel

# The key that limits the work items started at once, as a refusal names it.
LIMITS_STARTED = "limits.started"

# The key that limits the work items in progress one agent holds, as a refusal names it.
LIMITS_AGENT = "limits.agent"


class LimitsTable(BaseModel):
    """What `[limits]` holds; a key left out is no limit.

    Its own strict, closed model: this module cannot import `flowgraph.record.config`, which
    imports it.
    """

    model_config = ConfigDict(extra="forbid", strict=True)

    started: int | None = Field(default=None, ge=1)
    agent: int | None = Field(default=None, ge=1)


@dataclass(frozen=True)
class Limits:
    """The two limits: each a Limit, so no limit is a value and never a missing number."""

    started: Limit
    agent: Limit


def make_limits(table: LimitsTable) -> Limits:
    """The limits the table holds: UNLIMITED for a key it leaves out."""
    return Limits(_limit(table.started), _limit(table.agent))


def _limit(most: int | None) -> Limit:
    """The limit a count holds; UNLIMITED for none."""
    return UNLIMITED if most is None else Parallel(most)
