"""Install the built wheel of fgraph in a folder of its own per version, and link fgraph to it.

A folder holds one version, ROOT/0.59.0, built where it stays (a venv holds its own path, so it is
never renamed) and marked by the file .installed once fgraph --version has answered in it. A
version already marked is left alone. The link BIN/fgraph moves, by one rename, only to the latest
version, and only after the install; the latest KEEP versions are kept.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

MARK = ".installed"
VERSION = re.compile(r"\d+\.\d+\.\d+")
Run = Callable[[Sequence[str]], str]


def order(version: str) -> tuple[int, ...]:
    """The numbers of a version, so that 0.10.0 is above 0.9.0."""
    return tuple(int(number) for number in version.split("."))


def installed(root: Path) -> list[Path]:
    """The folders of the versions fully installed in root, the latest last."""
    found = [
        each for each in root.glob("*") if VERSION.fullmatch(each.name) and (each / MARK).is_file()
    ]
    return sorted(found, key=lambda each: order(each.name))


def build(wheel: Path, dest: Path, python: str, run: Run) -> None:
    """The wheel in a venv at dest; MARK is written last, when fgraph answers its version."""
    run(["uv", "venv", "--quiet", "--no-python-downloads", "--python", python, str(dest)])
    run(["uv", "pip", "install", "--quiet", "--python", str(dest / "bin" / "python"), str(wheel)])
    said = run([str(dest / "bin" / "fgraph"), "--version"])
    if said.split()[-1] != dest.name:
        raise RuntimeError(f"fgraph says {said.strip()!r} in the folder of {dest.name}")
    (dest / MARK).write_text(dest.name + "\n")


def link(bin_dir: Path, target: Path) -> None:
    """BIN/fgraph names target, replaced by one rename."""
    bin_dir.mkdir(parents=True, exist_ok=True)
    fresh = bin_dir / f".fgraph.{os.getpid()}"
    fresh.unlink(missing_ok=True)
    fresh.symlink_to(target)
    fresh.replace(bin_dir / "fgraph")


def prune(root: Path, keep: int, linked: Path) -> None:
    """Delete the versions older than the latest keep, never the folder linked names."""
    for each in installed(root)[:-keep]:
        if each != linked:
            shutil.rmtree(each)


def install(wheel: Path, root: Path, bin_dir: Path, python: str, keep: int, run: Run) -> str:
    """Install the version of wheel unless it is there; the line that says what was done."""
    version = wheel.name.split("-")[1]
    dest = root / version
    if (dest / MARK).is_file():
        return f"fgraph {version} is there, nothing installed, link left as is: {dest}"
    shutil.rmtree(dest, ignore_errors=True)
    try:
        build(wheel, dest, python, run)
    except BaseException:
        shutil.rmtree(dest, ignore_errors=True)
        raise
    latest = installed(root)[-1]
    if latest == dest:
        link(bin_dir, dest / "bin" / "fgraph")
    linked = (bin_dir / "fgraph").resolve().parents[1]
    prune(root, keep, linked)
    if latest == dest:
        return f"fgraph {version} installed and linked: {dest}"
    return f"fgraph {version} installed, link stays on {latest.name}: {dest}"


def main(argv: Sequence[str] | None = None) -> int:
    """The command line: the wheel, the folder of the versions, the bin folder, the python."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("--wheel", type=Path, required=True)
    ask.add_argument("--root", type=Path, required=True)
    ask.add_argument("--bin", type=Path, required=True)
    ask.add_argument("--python", required=True)
    ask.add_argument("--keep", type=int, default=5)
    args = ask.parse_args(argv)
    try:
        said = install(
            args.wheel,
            args.root,
            args.bin,
            args.python,
            args.keep,
            lambda c: subprocess.run(c, check=True, capture_output=True, text=True).stdout,
        )
    except (subprocess.CalledProcessError, RuntimeError, OSError) as failed:
        detail = (getattr(failed, "stderr", "") or str(failed)).strip()
        print(f"fgraph: error: the install failed, the link is where it was: {detail}")
        return 1
    print(said)
    return 0


if __name__ == "__main__":
    sys.exit(main())
