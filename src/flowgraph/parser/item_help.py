"""The help texts of fgraph release and of fgraph status, kept apart for their length."""

RELEASE_SAID = (
    "A run with no flag prints the plan and tags nothing. "
    "A Story an earlier release let through with no answer of fgraph verify is named on a "
    "line of its own, with the command that answers it, and does not hold the release. "
    "Such a Story is one whose When opens with the command that tags, as fgraph release --yes; "
    "a work item with no answer otherwise holds the release."
)

STATUS_SAID = (
    "After In Progress it lists the outside items in progress that the last fgraph tracker "
    "pull saw, the first 5 and then the count of the rest, and --all lists every one."
)
