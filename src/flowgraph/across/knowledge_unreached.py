"""The unreached lines of a record: live standing lines no query of fgraph reaches.

A view: it reads the record as plain data and changes nothing. A standing line is unreached when
its item is completed or removed and it governs no file and is about no term. A line whose item
is still in the Backlog or in progress is left out: it is reached through its item and ends when
the item lands.
"""

from collections.abc import Iterable
from datetime import UTC, tzinfo

from flowgraph.across.knowledge_list import KnowledgeEntry, knowledge_text
from flowgraph.across.relation_depends import record_standing
from flowgraph.feature import feature_bucket
from flowgraph.knowledge.model import StandingMark, mark_name
from flowgraph.parent import feature_id_text, parse_feature_id
from flowgraph.status import rows_by_id
from flowgraph.status.buckets import BACKLOG_BUCKET, IN_PROGRESS_BUCKET
from flowgraph.status.rows import held_rows_by_id
from flowgraph.store.store import Store

PENDING = (BACKLOG_BUCKET, IN_PROGRESS_BUCKET)
STANDING = mark_name(StandingMark())
NONE = "no unreached live standing lines in the record\n"


def pending_items(store: Store) -> frozenset[str]:
    """The ids of the work items and Features in Backlog or in progress, a blocked one too."""
    pending = {
        item
        for item, held in record_standing(store, held_rows_by_id).items()
        if held.bucket in PENDING
    }
    rows = rows_by_id(store).values()
    for text in store.features.find_feature_ids():
        held = store.features.load_feature(parse_feature_id(text))
        named = feature_id_text(held.id)
        if feature_bucket(held, [row.state for row in rows if row.parent == named]) in PENDING:
            pending.add(named)
    return frozenset(pending)


def unreached_entries(
    entries: Iterable[KnowledgeEntry], pending: frozenset[str]
) -> list[KnowledgeEntry]:
    """The standing entries of an item not pending that govern no file and are about no term."""
    return [
        entry
        for entry in entries
        if entry.mark == STANDING
        and entry.item not in pending
        and not entry.governs
        and not entry.about
    ]


def unreached_text(
    entries: list[KnowledgeEntry], kind: str | None, search: str | None, zone: tzinfo = UTC
) -> str:
    """The entries as fgraph knowledge writes them, or the one line saying there are none."""
    return knowledge_text(entries, kind, None, search, True, None, None, zone) if entries else NONE
