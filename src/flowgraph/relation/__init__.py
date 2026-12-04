"""The relations a work item names to other work items.

The relations are named here. What a command asks of them runs on the store of a record, whose
work items hold their relations through this package, so it is imported from its own module:
depends. The check of the relations as the record is read is flowgraph.graph.read.
"""

from flowgraph.relation.model import (
    RelationError,
    Relations,
    Standing,
    Waited,
    WaitedThrough,
    amended_by,
    closes_cycle,
    depended_on_by,
    make_relations,
    superseding,
    waits_through,
    with_depends_on,
)

__all__ = [
    "RelationError",
    "Relations",
    "Standing",
    "Waited",
    "WaitedThrough",
    "amended_by",
    "closes_cycle",
    "depended_on_by",
    "make_relations",
    "superseding",
    "waits_through",
    "with_depends_on",
]
