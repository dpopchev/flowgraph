"""The refusal of a landing beside a dirty checkout of main (B-0050).

The landing merges into the checkout of main, so a file changed there and not committed is
refused before anything is merged; the check reads and never writes, reverts or stashes.
"""

from pathlib import Path

from flowgraph.development.checkout_dirty import dirty_checkout
from flowgraph.development.commit import OpenGit
from flowgraph.development.way import LandError


def check_checkout_clean(item: str, record: Path, open_git: OpenGit) -> None:
    """Pass when the checkout of main holds no change not committed; else raise LandError.

    The message names each file dirty_checkout answers, joined in the order read.
    """
    files = dirty_checkout(record, open_git)
    if files:
        raise LandError(
            f"{item} cannot land: the checkout of main holds changes not committed:"
            f" {', '.join(files)} -- nothing is merged; commit each or take it back"
        )
