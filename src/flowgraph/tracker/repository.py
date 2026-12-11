"""The repository a pull request is opened in, read from the url of the remote main tracks.

Pure: the url is given, read by git at the edge; a url that names no git repository of Azure
DevOps is refused, said without its user part, which may hold a token.
"""

import re
from urllib.parse import unquote, urlsplit

from flowgraph.tracker.port import Repository, TrackerError

# The host of the https form of a remote of Azure DevOps.
HOST = "dev.azure.com"
# The host of the ssh form, and the end of the host of the older visualstudio.com form.
SSH_HOST = "ssh.dev.azure.com"
VISUAL_STUDIO = ".visualstudio.com"
# The collection an older url of visualstudio.com may name before the project.
COLLECTION = "DefaultCollection"
# The scp-like ssh form: a user, the host, then v3 and the organization, project and name.
_SCP = re.compile(r"[^@/:]+@ssh\.dev\.azure\.com:v3/([^/]+)/([^/]+)/([^/]+)")
# The part of a url before its host that names a user, with a password or a token after a colon.
_USER = re.compile(r"^(?P<scheme>[A-Za-z][A-Za-z0-9+.-]*://)?[^@/]*@")


def _without_user(url: str) -> str:
    """The url with its user part cut, so neither a user nor a token in it is said."""
    return _USER.sub(lambda found: found.group("scheme") or "", url, count=1)


def _refused(url: str) -> TrackerError:
    """The refusal of a url that names no git repository of Azure DevOps, its user part cut."""
    return TrackerError(
        f"the remote main tracks, {_without_user(url)}, is no git repository of Azure DevOps:"
        " a pull request is opened in one alone"
    )


def _named(url: str) -> list[str] | None:
    """The organization, the project and the name the url writes, in that order; None for a url
    of no form of Azure DevOps."""
    scp = _SCP.fullmatch(url)
    if scp is not None:
        return list(scp.groups())
    split = urlsplit(url)
    host = split.hostname or ""
    path = split.path.strip("/").split("/")
    if split.scheme == "ssh" and host == SSH_HOST and len(path) == 4 and path[0] == "v3":
        return path[1:]
    if split.scheme != "https":
        return None
    if host == HOST and len(path) == 4 and path[2] == "_git":
        return [path[0], path[1], path[3]]
    if host.endswith(VISUAL_STUDIO):
        path = path[1:] if path[:1] == [COLLECTION] else path
        if len(path) == 3 and path[1] == "_git":
            return [host.removesuffix(VISUAL_STUDIO), path[0], path[2]]
    return None


def repository_of(url: str) -> Repository:
    """The repository of Azure DevOps the url of a remote names, each part read as it says.

    Reads https://dev.azure.com/ORG/PROJECT/_git/NAME, a user before the host or not, the ssh
    forms git@ssh.dev.azure.com:v3/ORG/PROJECT/NAME and ssh://git@ssh.dev.azure.com/v3/..., and
    https://ORG.visualstudio.com/PROJECT/_git/NAME, DefaultCollection before the project or not.
    Raises TrackerError naming the url, its user part cut, for any other url.
    """
    named = _named(url)
    if named is None:
        raise _refused(url)
    organization, project, name = (unquote(part) for part in named)
    return Repository(organization, project, name)
