"""Time the five questions, about --through four times and graph, in one process as mcp runs them.

The import of flowgraph.cli and the start of the interpreter are left out: a run is timed around
the call of run() on the effects main() of flowgraph.entry gives a read. Each question is asked
once untimed to warm the process, then --times times; the medians are printed against the bound.
"""

import argparse
import statistics
import sys
import tempfile
import time
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from functools import partial
from pathlib import Path

from flowgraph.cli import open_files, open_git, read_config, record_named, run
from tests.bench.synthetic import synthetic_record

NAMES = ("waits for", "touched", "rules", "graph", "term")


def timed_line(name: str, seconds: Sequence[float], bound_ms: float) -> tuple[str, bool]:
    """The line of one question with its median in milliseconds, and whether the median holds.

    The median holds when it is at or below the bound in milliseconds.
    """
    ms = 1000 * statistics.median(seconds)
    line = f"{name}  median {ms:.1f} ms of {len(seconds)} runs  bound {bound_ms:.1f} ms"
    return line, ms <= bound_ms


def ask_seconds(fgraph: Callable[..., int], name: str, asked: Sequence[str], base: Path) -> float:
    """One run of fgraph on the question, its seconds; raises SystemExit when it does not exit 0."""
    errors: list[str] = []
    start = time.perf_counter()
    status = fgraph(list(asked), base, write=lambda _: 0, write_error=errors.append)
    seconds = time.perf_counter() - start
    if status != 0:
        last = errors[-1].strip() if errors else "no error line"
        raise SystemExit(f"{name}: exit {status}: {last}")
    return seconds


def main(argv: Sequence[str] | None = None) -> int:
    """Time the five questions on a synthetic record; return 1 when a median is above the bound."""
    parser = argparse.ArgumentParser(
        description="Time the five questions across several edges and the graph."
    )
    parser.add_argument("--files", type=int, default=1500)
    parser.add_argument("--times", type=int, default=100)
    parser.add_argument("--bound-ms", type=float, required=True)
    args = parser.parse_args(argv)
    fgraph = partial(
        run,
        is_dir=Path.is_dir,
        open_store=open_files,
        open_git=open_git,
        now=lambda: datetime.now(UTC),
        load_config=read_config,
        find_named=record_named,
    )
    held = True
    with tempfile.TemporaryDirectory(prefix="fgraph-bench-") as directory:
        base = Path(directory)
        questions = synthetic_record(base, files=args.files)
        asked = (
            questions.waits,
            questions.touched,
            questions.rules,
            questions.graph,
            questions.term,
        )
        for name, argv_of in zip(NAMES, asked, strict=True):
            ask_seconds(fgraph, name, argv_of, base)
            seconds = [ask_seconds(fgraph, name, argv_of, base) for _ in range(args.times)]
            line, holds = timed_line(name, seconds, args.bound_ms)
            print(line)
            held = held and holds
    if not held:
        print(f"above the bound of {args.bound_ms} ms", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
