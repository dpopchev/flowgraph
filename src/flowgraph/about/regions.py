"""The regions fgraph about reads: folders of the repository root (S-0391).

A region is the folder named in `about.regions`, `src` when the key is not set (S-0391). A folder is
what holds a file git tracks or could add; the files are listed by the caller, pure here.
"""

import json
from collections.abc import Callable, Sequence
from functools import partial

from flowgraph.about.exclude_note import noted
from flowgraph.about.exclude_refusal import refuse_exclude
from flowgraph.development.commit import Said
from flowgraph.development.work_tree import WorkTree
from flowgraph.record.config import ConfigError
from flowgraph.record.config_key import ABOUT_REGIONS


def region_refusal(text: str, files: Sequence[str]) -> str | None:
    """The line refusing the value of about.regions that names a region which is no folder.

    The value is folders separated by commas, each a folder of the repository root that holds a
    file of the paths given, which are those of the whole work tree; None when each does.
    """
    for name in (each.strip().strip("/") for each in text.split(",")):
        if name and ("/" in name or not any(path.startswith(f"{name}/") for path in files)):
            return (
                f"{ABOUT_REGIONS} is {json.dumps(text)}: {name} is no folder of the repository root"
            )
    return None


def refuse_regions(key: str, value: str, work_tree: WorkTree | None) -> None:
    """Refuse the value of about.regions that names a region the work tree holds no folder of.

    Raises ConfigError naming the key and the region, also for a record in no git work tree; any
    other key is let by.
    """
    if key != ABOUT_REGIONS:
        return
    names = [each.strip().strip("/") for each in value.split(",")]
    files = work_tree.source_files([each for each in names if each]) if work_tree else []
    if (refusal := region_refusal(value, files)) is not None:
        raise ConfigError(refusal)


def refuse_about(key: str, value: str, work_tree: WorkTree | None) -> Callable[[Said], Said]:
    """Refuse the value of about.regions or about.exclude that names nothing the work tree holds.

    Raises ConfigError as refuse_regions and refuse_exclude do; any other key is let by. Returns
    what adds to the said of the set the note of each path of about.exclude not there yet.
    """
    refuse_regions(key, value, work_tree)
    return partial(noted, refuse_exclude(key, value, work_tree))


def no_region_line(regions: Sequence[str]) -> str:
    """The one line of a listing when no region holds a file."""
    return (
        f"no region: no file in {', '.join(f'{each}/' for each in regions)}"
        f" ({ABOUT_REGIONS} lists the regions)\n"
    )
