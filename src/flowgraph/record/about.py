"""What fgraph about reads: `[about] regions` and `exclude` of config.toml (S-0391, S-0402).

Regions are folders of the repository root separated by commas, `src` unless the file names
others; whether a folder holds a file is told when the key is set (flowgraph.about.regions), never
by the file. Exclude is paths from the repository root separated by commas, each a file or a
folder, read by neither fgraph about TERM --domains nor fgraph shortfall; none unless set, and
whether a path names a file is told when the key is set (flowgraph.about.exclude_refusal).
"""

from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field


@dataclass(frozen=True)
class About:
    """What fgraph about reads: the regions, src by default, and the paths left out, none."""

    regions: tuple[str, ...] = ("src",)
    exclude: tuple[str, ...] = ()


class AboutTable(BaseModel):
    """What `[about]` holds; a key left out is its default. Strict, as every table of the file."""

    model_config = ConfigDict(extra="forbid", strict=True)

    # Folders of the repository root separated by commas, not blank: the regions read for a term.
    regions: str = Field(default="src", pattern=r"\S")
    # Paths from the repository root separated by commas, not blank: read by no listing of about.
    exclude: str | None = Field(default=None, pattern=r"\S")


def make_about(table: AboutTable) -> About:
    """The regions and the excluded paths the table lists, each without its closing slash."""
    left = (table.exclude or "").split(",")
    return About(
        tuple(path.strip().strip("/") for path in table.regions.split(",")),
        tuple(path.strip().rstrip("/") for path in left if path.strip().rstrip("/")),
    )
