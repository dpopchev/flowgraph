"""The parser of seed, which builds a throwaway record, and the lines it says."""

import argparse
from collections.abc import Callable
from pathlib import Path

from flowgraph.command.seed import SeedError, Seeding
from flowgraph.parser.base import Commands, new_command

# Build the state a seeding names; the lines of its steps, the path last. Raises SeedError.
Seed = Callable[[Seeding], list[str]]

DEVELOPMENT_ON = "on"
DEVELOPMENT_OFF = "off"


def seed_command(commands: Commands) -> argparse.ArgumentParser:
    """The parser of seed, which makes a git repository and its record in a state it is told."""
    seed = new_command(
        commands,
        "seed",
        "build a throwaway record in a new directory, in the state the options name",
    )
    seed.add_argument(
        "seed_dir",
        metavar="DIR",
        type=Path,
        help="the directory to build in: it is made, or empty, and its parent exists",
    )
    seed.add_argument(
        "--development",
        default=DEVELOPMENT_ON,
        choices=(DEVELOPMENT_ON, DEVELOPMENT_OFF),
        metavar="on|off",
        help="the value development.enabled has in the record at the end; on by default",
    )
    seed.add_argument(
        "--landed",
        type=int,
        default=0,
        metavar="N",
        help="N Stories S-0001 to S-000N, each with one Task worked and committed in the "
        "repository, completed and verified yes; none by default",
    )
    seed.add_argument(
        "--finding",
        action="append",
        default=[],
        metavar="ID=TEXT",
        help="an open finding on the landed Story ID, noted after the landings; the first = "
        "splits, so TEXT may hold one; once per finding",
    )
    return seed


def seed_said(
    args: argparse.Namespace,
    cwd: Path,
    seed: Seed,
    write: Callable[[str], object],
    write_error: Callable[[str], object],
    usage: str,
) -> int:
    """Build the state the arguments name and write its lines; 2 and the refusal when it fails."""
    seeding = Seeding(
        cwd / args.seed_dir,
        development=args.development == DEVELOPMENT_ON,
        landed=args.landed,
        findings=tuple(args.finding),
    )
    try:
        lines = seed(seeding)
    except SeedError as error:
        write_error(f"{usage}fgraph: error: {error}\n")
        return 2
    write("".join(f"{line}\n" for line in lines))
    return 0
