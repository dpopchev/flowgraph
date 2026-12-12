"""Azure DevOps: the read of the default area and the current iteration of a team.

Pure but for the injected send; no message built here holds the token.
"""

from collections.abc import Mapping
from urllib.parse import quote

from flowgraph.tracker.azure import API, HOST, AzureRequest, Send, read
from flowgraph.tracker.port import TrackerAccess
from flowgraph.tracker.port_team import ReadTeam, TeamDefaults

# The answer of Azure DevOps to a current iteration read of a team that has none.
NOT_FOUND = 404


def _get(access: TrackerAccess, team: str, path: str) -> AzureRequest:
    """The GET of a team setting of the project, the name of the team quoted."""
    base = f"{HOST}/{access.organization}/{access.project}/{quote(team)}/_apis/work/teamsettings"
    return AzureRequest("GET", f"{base}/{path}", ())


def _text(got: Mapping[str, object], key: str) -> str | None:
    """The text the key holds, none when it holds none or an empty one."""
    value = got.get(key)
    return value if isinstance(value, str) and value else None


def _current(got: Mapping[str, object]) -> str | None:
    """The path of the first iteration of the answer, none when it lists none."""
    listed = got.get("value")
    first = listed[0] if isinstance(listed, list) and listed else None
    return _text(first, "path") if isinstance(first, dict) else None


def _path_of(got: Mapping[str, object], key: str, project: str) -> str | None:
    """The path of the iteration the key holds, none when it holds none.

    The settings give a path relative to the project, starting with a backslash; the project
    name is put before it, so the path is the full one the current iteration gives.
    """
    value = got.get(key)
    path = _text(value, "path") if isinstance(value, dict) else None
    return f"{project}{path}" if path is not None and path.startswith("\\") else path


def _current_of(send: Send, request: AzureRequest) -> str | None:
    """The current iteration of the team: none on the 404 of a team with no current iteration."""
    answer = send(request)
    if answer.status == NOT_FOUND:
        return None
    return _current(read(request, answer))


def _settings_iteration(send: Send, access: TrackerAccess, team: str) -> str | None:
    """The default iteration of the team's settings, else its backlog iteration, none if neither."""
    base = f"{HOST}/{access.organization}/{access.project}/{quote(team)}/_apis/work/teamsettings"
    request = AzureRequest("GET", f"{base}?{API}", ())
    got = read(request, send(request))
    return _path_of(got, "defaultIteration", access.project) or _path_of(
        got, "backlogIteration", access.project
    )


def team_read_by(send: Send, access: TrackerAccess) -> ReadTeam:
    """The callable that reads the defaults of a team through send.

    The current iteration is read first; only when the team has none (a 404 or an empty list)
    the settings are read, for the default iteration, then the backlog iteration, none when both
    are missing. Raises TokenRefusedError on 401 or 203, TrackerError on any other failure.
    """

    def read_team(team: str) -> TeamDefaults:
        area = _get(access, team, f"teamfieldvalues?{API}")
        iteration = _get(access, team, f"iterations?$timeframe=current&{API}")
        area_path = _text(read(area, send(area)), "defaultValue")
        current = _current_of(send, iteration)
        if current is None:
            current = _settings_iteration(send, access, team)
        return TeamDefaults(area_path, current)

    return read_team
