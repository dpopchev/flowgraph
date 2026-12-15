"""The Model Context Protocol fgraph mcp answers, JSON-RPC 2.0, one message a line (F-0022).

A request is answered by one line, a notification by none; the methods are those of a server of
tools alone, initialize, ping, tools/list and tools/call; any other is refused as not found, so a
client that asks a newer method first, as Claude Code 2.1.331 asks server/discover, falls back to
initialize.
"""

import json
from collections.abc import Callable, Sequence
from typing import Any, Literal

from pydantic import BaseModel, StrictInt, StrictStr, ValidationError

from flowgraph.mcp.tools import (
    Command,
    Ran,
    Tool,
    ToolArgumentsError,
    command_of,
    ran_result,
    refused_result,
    tool_listed,
)

# The versions of the protocol answered, the newest first.
VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
NAME = "fgraph"
# The one sentence initialize gives a session, naming the tool context it calls first.
INSTRUCTIONS = (
    "Call the tool context at the start of a session: it answers the status, the terms and the "
    "standing lines of the record, as fgraph context prints them; every tool takes the directory "
    "to run in, the checkout of main or the worktree of a work item, and an id is as S-0001, "
    "T-0001 or R-0001."
)
PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
INTERNAL_ERROR = -32603

# Run one command of fgraph in its directory; what it left: a refusal of fgraph is its exit status
# and its line, not a raise.
RunCommand = Callable[[Command], Ran]

# The version of fgraph installed now, read at each call of a tool.
InstalledVersion = Callable[[], str]


class Request(BaseModel):
    """A message of a client: a request when it holds an id, else a notification."""

    jsonrpc: Literal["2.0"]
    method: str
    id: StrictInt | StrictStr | None = None
    params: dict[str, Any] = {}


def replied(
    line: str,
    tools: Sequence[Tool[Any]],
    run_command: RunCommand,
    version: str,
    installed: InstalledVersion,
) -> str | None:
    """The one line that answers a line read, or None for a notification.

    A call of a tool answered while installed() differs from version, the one running, says so
    and asks to reconnect the session, whatever its outcome.
    """
    try:
        message = json.loads(line)
    except json.JSONDecodeError:
        return _error(None, PARSE_ERROR, "Parse error")
    try:
        request = Request.model_validate(message)
    except ValidationError:
        return _error(None, INVALID_REQUEST, "Invalid Request")
    if "id" not in request.model_fields_set:
        return None
    id_ = request.id
    params = request.params
    match request.method:
        case "initialize":
            asked = params.get("protocolVersion")
            chosen = asked if asked in VERSIONS else VERSIONS[0]
            return _result(
                id_,
                {
                    "protocolVersion": chosen,
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": NAME, "version": version},
                    "instructions": INSTRUCTIONS,
                },
            )
        case "ping":
            return _result(id_, {})
        case "tools/list":
            return _result(id_, {"tools": [tool_listed(tool) for tool in tools]})
        case "tools/call":
            return _called(id_, params, tools, run_command, version, installed)
        case _:
            return _error(id_, METHOD_NOT_FOUND, f"Method not found: {request.method}")


def _called(
    id_: int | str | None,
    params: dict[str, Any],
    tools: Sequence[Tool[Any]],
    run_command: RunCommand,
    running: str,
    installed: InstalledVersion,
) -> str:
    """The reply to a call of a tool: its result, a tool error, or an error of the protocol."""
    name = params.get("name")
    tool = next((each for each in tools if each.name == name), None)
    if tool is None:
        return _error(id_, INVALID_PARAMS, f"Unknown tool: {name}")
    try:
        command = command_of(tool, params.get("arguments", {}))
    except ToolArgumentsError as refused:
        return _result(id_, _noted(refused_result(str(refused)), running, installed))
    try:
        ran = run_command(command)
    except Exception as raised:  # the one boundary of a call: the server answers and goes on
        message = f"{type(raised).__name__}: {raised}"
        return _error(id_, INTERNAL_ERROR, _reconnecting(message, running, installed))
    return _result(id_, _noted(ran_result(ran), running, installed))


def _reconnecting(message: str, running: str, installed: InstalledVersion) -> str:
    """The message, followed by the text to reconnect when the installed version is not running."""
    now = installed()
    if now == running:
        return message
    return (
        f"{message}\nfgraph mcp {running} is running, fgraph {now} is installed: "
        "reconnect the session (in Claude Code, /mcp) to run the installed version."
    )


def _noted(result: dict[str, Any], running: str, installed: InstalledVersion) -> dict[str, Any]:
    """The result with one more text to reconnect when the installed version is not running."""
    text = _reconnecting("", running, installed).lstrip("\n")
    if not text:
        return result
    return {**result, "content": [*result["content"], {"type": "text", "text": text}]}


def _error(id_: int | str | None, code: int, message: str) -> str:
    """The line of an error reply."""
    return json.dumps({"jsonrpc": "2.0", "id": id_, "error": {"code": code, "message": message}})


def _result(id_: int | str | None, result: dict[str, Any]) -> str:
    """The line of a result reply."""
    return json.dumps({"jsonrpc": "2.0", "id": id_, "result": result})
