"""The commands of a page of docs/, read so a test runs them and the page cannot rot (S-0181)."""

import re
from collections.abc import Sequence
from dataclasses import dataclass

MARKER = "@@page-command"
FENCE = "```"
# The seconds a process of a page is waited for. The wait ends when the process does, so the limit
# only guards against a hang: it is far above what a loaded machine takes.
HANG_GUARD = 900


@dataclass(frozen=True)
class Block:
    """One fenced block of a page: the word after the fence and its lines."""

    fence: str
    lines: tuple[str, ...]


@dataclass(frozen=True)
class Command:
    """One command of a sh block and the lines the page says it prints."""

    line: str
    printed: tuple[str, ...]


def blocks(text: str) -> list[Block]:
    """The fenced blocks of the text, in order."""
    found: list[Block] = []
    fence: str | None = None
    held: list[str] = []
    for line in text.splitlines():
        if fence is None and line.startswith(FENCE):
            fence, held = line[len(FENCE) :].strip(), []
        elif fence is not None and line.startswith(FENCE):
            found.append(Block(fence, tuple(held)))
            fence = None
        elif fence is not None:
            held.append(line)
    return found


def commands(lines: Sequence[str]) -> list[Command]:
    """The commands of the lines of one sh block, each with the lines written under it."""
    joined: list[str] = []
    carry = ""
    for line in lines:
        if carry:
            line = carry + line.lstrip()
            carry = ""
        if line.endswith(" \\"):
            carry = line[:-1]
        else:
            joined.append(line)
    found: list[tuple[str, list[str]]] = []
    for line in joined:
        if not line.strip():
            continue
        if line.startswith("#"):
            if found:
                found[-1][1].append(line[2:] if line.startswith("# ") else line[1:])
        else:
            found.append((line, []))
    return [Command(line, tuple(printed)) for line, printed in found]


def _pattern(expected: str) -> re.Pattern[str]:
    parts = re.split(r"(<[a-z]+>)", expected)
    word = re.compile(r"<[a-z]+>")
    return re.compile("".join(".*" if word.fullmatch(p) else re.escape(p) for p in parts))


def shown(expected: Sequence[str], printed: Sequence[str]) -> bool:
    """Whether the expected lines are among the printed ones in order; <word> is any text."""
    rest = iter(printed)
    return all(any(_pattern(want).fullmatch(got) for got in rest) for want in expected)


def script(commands: Sequence[Command]) -> str:
    """One shell script of the commands, each followed by a marker line holding its status."""
    return "".join(f"{c.line}\nprintf '%s %d\\n' {MARKER} \"$?\"\n" for c in commands)


def split(out: str) -> list[tuple[int, str]]:
    """The status and the printed text of each command, cut at the marker lines."""
    found: list[tuple[int, str]] = []
    held = ""
    for line in out.splitlines(keepends=True):
        if line.startswith(MARKER + " "):
            found.append((int(line.split()[1]), held))
            held = ""
        else:
            held += line
    return found
