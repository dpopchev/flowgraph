"""The repository a pull request is opened in, read from the url of the remote main tracks."""

import pytest

from flowgraph.tracker.port import Repository, TrackerError
from flowgraph.tracker.repository import repository_of

pytestmark = pytest.mark.model

REPOSITORY = Repository("org", "Proj", "repo")


def test_the_https_form_gives_the_organization_the_project_and_the_name() -> None:
    assert repository_of("https://dev.azure.com/org/Proj/_git/repo") == REPOSITORY


def test_the_https_form_with_a_user_gives_the_same() -> None:
    assert repository_of("https://org@dev.azure.com/org/Proj/_git/repo") == REPOSITORY


def test_a_part_written_with_a_percent_is_read_as_it_says() -> None:
    assert repository_of("https://dev.azure.com/org/My%20Proj/_git/repo") == Repository(
        "org", "My Proj", "repo"
    )


def test_a_url_of_another_host_is_refused_naming_it() -> None:
    with pytest.raises(TrackerError) as error:
        repository_of("https://github.com/org/repo.git")
    assert str(error.value) == (
        "the remote main tracks, https://github.com/org/repo.git, is no git repository of"
        " Azure DevOps: a pull request is opened in one alone"
    )


def test_a_url_refused_is_said_without_its_user_part() -> None:
    with pytest.raises(TrackerError) as error:
        repository_of("https://someone:secret@github.com/org/repo.git")
    assert str(error.value).startswith("the remote main tracks, https://github.com/org/repo.git,")


def test_an_https_url_of_azure_devops_with_no_repository_is_refused() -> None:
    with pytest.raises(TrackerError):
        repository_of("https://dev.azure.com/org/Proj")


@pytest.mark.parametrize(
    "url",
    [
        "git@ssh.dev.azure.com:v3/org/Proj/repo",
        "ssh://git@ssh.dev.azure.com/v3/org/Proj/repo",
        "https://org.visualstudio.com/Proj/_git/repo",
        "https://org@org.visualstudio.com/Proj/_git/repo",
        "https://org.visualstudio.com/DefaultCollection/Proj/_git/repo",
    ],
    ids=["ssh-scp", "ssh-url", "visualstudio", "visualstudio-user", "visualstudio-collection"],
)
def test_the_ssh_and_visualstudio_forms_give_the_same_repository(url: str) -> None:
    assert repository_of(url) == REPOSITORY


def test_an_ssh_url_of_another_host_is_refused() -> None:
    with pytest.raises(TrackerError):
        repository_of("git@github.com:org/repo.git")
