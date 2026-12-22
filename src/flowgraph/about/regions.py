"""The regions fgraph about reads: folders of the repository root (S-0391).

A region is the folder named in `about.regions`, `src` when the key is not set (S-0391).
"""

from collections.abc import Sequence

from flowgraph.record.config_key import ABOUT_REGIONS


def no_region_line(regions: Sequence[str]) -> str:
    """The one line of a listing when no region holds a file."""
    return (
        f"no region: no file in {', '.join(f'{each}/' for each in regions)}"
        f" ({ABOUT_REGIONS} lists the regions)\n"
    )
