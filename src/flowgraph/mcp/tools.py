"""A tool of fgraph mcp is one command of fgraph an agent calls over stdio.

It names its arguments as a pydantic model, which is both the JSON Schema tools/list gives and the
check of the arguments of a call; the command it runs is the argv of fgraph it builds from them,
run in the directory the call names; what the command printed is the result, its output when it
exits 0, else its one line of refusal as a tool error.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, ClassVar

from pydantic import BaseModel, ConfigDict, ValidationError

# The refusal of the arguments of a call: the tool, the first field refused and pydantic's message.
REFUSED_ARGUMENTS = "the arguments of {tool} are refused: {field}: {message}"

# The refusal of a positional word that begins with a dash, and what each kind of word is.
DASH_REFUSED = "refused: {word} is no {what}: {noun} does not begin with a dash"
DASH_KINDS = {
    "id": ("id of an item", "an id"),
    "name": ("name of a term", "a name"),
    "key": ("key of the configuration", "a key"),
    "value": ("value of a key", "a value"),
    "title": ("title of an item", "a title"),
    "kind": ("kind of a relation", "a kind"),
    "ref": ("ref of a line", "a ref"),
}


class ToolArgumentsError(ValueError):
    """The arguments of a call are not those of its tool."""


class ToolArguments(BaseModel):
    """The arguments every tool takes, the base of each tool's own."""

    model_config = ConfigDict(extra="forbid")

    # The fields its command reads as a positional word, each with its kind: id, name, key, value,
    # title or kind. A value of one that begins with a dash is refused before the command is built.
    words: ClassVar[dict[str, str]] = {}

    directory: str


@dataclass(frozen=True)
class Tool[A: ToolArguments]:
    """A command of fgraph an agent calls: its name, its arguments and the argv they build."""

    name: str
    description: str
    arguments: type[A]
    argv: Callable[[A], list[str]]


@dataclass(frozen=True)
class Command:
    """One run of fgraph: the directory it runs in and its argv."""

    directory: Path
    argv: list[str]


@dataclass(frozen=True)
class Ran:
    """What a run of fgraph left: its exit status, its output, its error output and its stdout.

    The stdout is what the command printed itself, a gate's lines included, before its output.
    """

    status: int
    out: str
    err: str
    shown: str = ""


def _lean(schema: Any, *, root: bool = False) -> Any:
    """The JSON Schema without title, default, model docstring, a null branch of anyOf or a false
    additionalProperties: the server's own check refuses an unknown argument all the same."""
    if isinstance(schema, list):
        return [_lean(item) for item in schema]
    if not isinstance(schema, dict):
        return schema
    node = {
        key: (_lean_named(value) if key in ("properties", "$defs") else _lean(value))
        for key, value in schema.items()
        if key not in ("title", "default")
        and not (root and key == "description")
        and not (key == "additionalProperties" and value is False)
    }
    branches = node.get("anyOf")
    if isinstance(branches, list):
        kept = [branch for branch in branches if branch != {"type": "null"}]
        if len(kept) == 1 and isinstance(kept[0], dict):
            del node["anyOf"]
            return {**kept[0], **node}
    return node


def _lean_named(named: Any) -> Any:
    """The members of a properties or $defs map, leaned, their names kept."""
    return {name: _lean(schema) for name, schema in named.items()}


def tool_listed(tool: Tool[Any]) -> dict[str, Any]:
    """The tool as tools/list gives it, its input schema lean."""
    return {
        "name": tool.name,
        "description": tool.description,
        "inputSchema": _lean(_inlined(tool.arguments.model_json_schema()), root=True),
    }


def _inlined(schema: dict[str, Any]) -> dict[str, Any]:
    """The schema with each reference to a definition replaced by the schema it names, which sorts
    its keys as the schema of a Literal does; the definitions are dropped.

    The schema of an Enum is then written where the argument is, as that of a Literal is, and the
    docstring of the Enum, which a definition holds, is not listed.
    """
    defs = schema.pop("$defs", {})

    def walk(node: Any) -> Any:
        if isinstance(node, list):
            return [walk(each) for each in node]
        if not isinstance(node, dict):
            return node
        named = defs[node["$ref"].rsplit("/", 1)[1]] if "$ref" in node else {}
        kept = {key: walk(value) for key, value in node.items() if key != "$ref"}
        merged = {**{key: value for key, value in named.items() if key != "description"}, **kept}
        return dict(sorted(merged.items())) if named else merged

    return walk(schema)


def command_of(tool: Tool[Any], arguments: Mapping[str, object]) -> Command:
    """The command a call of the tool runs, or ToolArgumentsError when its arguments are refused.

    A relative directory is kept as given, so it is read from the directory the server runs in.
    """
    try:
        given = tool.arguments.model_validate(arguments)
    except ValidationError as error:
        first = error.errors()[0]
        field = ".".join(str(part) for part in first["loc"])
        refused = REFUSED_ARGUMENTS.format(tool=tool.name, field=field, message=first["msg"])
        raise ToolArgumentsError(refused) from error
    for field, kind in tool.arguments.words.items():
        value = getattr(given, field)
        for each in value if isinstance(value, list) else [value]:
            if isinstance(each, str) and each.startswith("-"):
                what, noun = DASH_KINDS[kind]
                raise ToolArgumentsError(DASH_REFUSED.format(word=each, what=what, noun=noun))
    return Command(Path(given.directory), tool.argv(given))


def ran_result(ran: Ran) -> dict[str, Any]:
    """The result of a call: the output of a run that exited 0, else its refusal as a tool error.

    A refusal holds what the command printed on stdout before its last error line.
    """
    if ran.status != 0:
        lines = [line for line in ran.err.splitlines() if line.strip()]
        refusal = lines[-1] if lines else f"fgraph exited with status {ran.status}"
        return refused_result(ran.shown + refusal)
    texts = [ran.shown + ran.out, *([ran.err] if ran.err else [])]
    return {"content": [{"type": "text", "text": text} for text in texts]}


def refused_result(text: str) -> dict[str, Any]:
    """The result of a call that failed: the text as a tool error."""
    return {"content": [{"type": "text", "text": text}], "isError": True}
