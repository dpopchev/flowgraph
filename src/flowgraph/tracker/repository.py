"""The repository a pull request is opened in, read from the url of the remote main tracks.

Pure: the url is given, read by git at the edge; a url that names no git repository of Azure
DevOps is refused, said without its user part, which may hold a token.
"""

import re
from urllib.parse import unquote, urlsplit

from flowgraph.tracker.port import Repository, TrackerError

# The host of the https form of a remote of Azure DevOps.
HOST = "dev.azure.com"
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


def repository_of(url: str) -> Repository:
    """The repository of Azure DevOps the url of a remote names, each part read as it says.

    Reads https://dev.azure.com/ORG/PROJECT/_git/NAME, a user before the host or not. Raises
    TrackerError naming the url, its user part cut, for any other url.
    """
    split = urlsplit(url)
    parts = split.path.strip("/").split("/")
    if split.scheme != "https" or split.hostname != HOST or len(parts) != 4 or parts[2] != "_git":
        raise _refused(url)
    organization, project, _, name = (unquote(part) for part in parts)
    return Repository(organization, project, name)
