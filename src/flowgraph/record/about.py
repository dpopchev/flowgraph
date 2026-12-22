"""The regions fgraph about reads: `[about] regions` of config.toml (S-0391).

Folders of the repository root separated by commas, `src` unless the file names others; whether a
folder holds a file is told when the key is set (flowgraph.about.regions), never by the file.
"""

from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field


@dataclass(frozen=True)
class About:
    """What fgraph about reads: the regions, folders of the repository root, src by default."""

    regions: tuple[str, ...] = ("src",)


class AboutTable(BaseModel):
    """What `[about]` holds; a key left out is its default. Strict, as every table of the file."""

    model_config = ConfigDict(extra="forbid", strict=True)

    # Folders of the repository root separated by commas, not blank: the regions read for a term.
    regions: str = Field(default="src", pattern=r"\S")


def make_about(table: AboutTable) -> About:
    """The regions the table lists, each without its closing slash."""
    return About(tuple(path.strip().strip("/") for path in table.regions.split(",")))
