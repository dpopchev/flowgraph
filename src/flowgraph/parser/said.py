"""The descriptions of the commands, actions and groups that hold none of their own (S-0384).

One sentence each, in the words of docs/reference.md, under the path of the command.
"""

from flowgraph.work_kind import WorkKind

CommandPath = tuple[str, ...]

SAID: dict[CommandPath, str] = {
    ("about",): (
        "fgraph about lists every link of an item, a Feature, a term or a file, "
        "or reads a workflow over its terms."
    ),
    ("amend",): (
        "fgraph amend rewrites a work item, a Feature or a Task, each part by its own option, "
        "in Backlog as it is and once started with --deviation, and a term in place."
    ),
    ("add",): (
        "fgraph add files a work item, a Feature, a Task or a term in the record, by its kind."
    ),
    ("add", WorkKind.BUG): (
        "fgraph add bug files a Bug, a behavior that fails, "
        "with what was observed, what was expected and how it is reproduced."
    ),
    ("add", WorkKind.FEATURE): (
        "fgraph add feature files a Feature, a bigger outcome that groups work items, "
        "with its criteria."
    ),
    ("add", WorkKind.RISK): (
        "fgraph add risk files a Risk, an event that may happen, with its trigger and its impact."
    ),
    ("add", WorkKind.SPIKE): (
        "fgraph add spike files a Spike, a question to answer, with a hypothesis answered "
        "yes or no, or with options compared on measures."
    ),
    ("add", WorkKind.STORY): (
        "fgraph add story files a Story, the work whose end is a behavior the user runs "
        "and did not have, with its Given, When and Then."
    ),
    ("add", "task"): (
        "fgraph add task files a Task under a work item, "
        "with its title, its expected output and its check."
    ),
    ("add", WorkKind.UPKEEP): (
        "fgraph add upkeep files an Upkeep, the work that keeps a behavior and changes "
        "its inside, with its Given, When and Then."
    ),
    ("block",): (
        "fgraph block blocks a started work item, Task or Feature, "
        "with the reason and who or what it waits on."
    ),
    ("unblock",): "fgraph unblock puts a blocked work item, Task or Feature back to work.",
    ("brief",): "fgraph brief prints the whole brief of a work item for an agent.",
    ("commit",): (
        "fgraph commit commits the work of a Task in its worktree, "
        "with the ids of the work item and the Task in the message."
    ),
    ("complete",): (
        "fgraph complete completes a Task with the commit that holds its work, "
        "a work item once its Tasks are completed, a Feature, or a Risk by its answer."
    ),
    ("config",): (
        "fgraph config shows the configuration of the record, sets a key "
        "and takes a setting back with unset."
    ),
    ("config", "show"): "fgraph config show lists every key of the configuration with its value.",
    ("config", "set"): (
        "fgraph config set writes one key of the configuration into the file of the record. "
        "The value none is refused for a key of free text, since none is how a key that is "
        "not set is shown; fgraph config unset KEY clears it."
    ),
    ("config", "unset"): (
        "fgraph config unset takes a key of the configuration back to its default."
    ),
    ("context",): (
        "fgraph context prints the status, terms and standing lines a session starts from."
    ),
    ("delivery",): (
        "fgraph delivery prints what the commit of a last Task, a landing and a release "
        "each run, and the command that sets a step that is off."
    ),
    ("flow",): "fgraph flow prints the work items completed per week and their cycle time.",
    ("goal",): "fgraph goal prints the /goal line that starts the work items of a Feature.",
    ("graph",): "fgraph graph exports the whole record as one JSON document another tool reads.",
    ("hand",): "fgraph hand hands a started work item over to another agent, by name.",
    ("knowledge",): (
        "fgraph knowledge lists the lines of knowledge of every work item and Feature, "
        "the last noted first, and narrows them by term, kind or side."
    ),
    ("mcp",): "fgraph mcp serves the record to an agent session as tools, over stdio.",
    ("note",): (
        "fgraph note adds a finding, a decision or a deviation to a work item, "
        "or a progress note to a Task."
    ),
    ("place",): (
        "fgraph place places a line of knowledge on the side of the project "
        "or the side of the process."
    ),
    ("remove",): (
        "fgraph remove takes a work item, a Task or a Feature out of the record with the "
        "reason, and keeps it as Removed, or deletes a term nothing names."
    ),
    ("reorder",): "fgraph reorder orders the Backlog by putting one item right before another.",
    ("record",): (
        "fgraph record carries the commits of the record to the remote main, by its action push."
    ),
    ("record", "push"): (
        "fgraph record push carries the commits of the record on main to the remote."
    ),
    ("scope",): (
        "fgraph scope tells whether the brief of the started Task allows a write to a path."
    ),
    ("seed",): (
        "fgraph seed builds a throwaway record, with the state its options name, "
        "for a session that needs one."
    ),
    ("show",): "fgraph show prints one item, one line of knowledge or one term whole.",
    ("start",): (
        "fgraph start starts a work item, a Feature (through its first work item) or a Task, "
        "and with no id the first item of the Backlog that can start."
    ),
    ("sync",): (
        "fgraph sync merges main into the branch of a started work item when main moved, "
        "run in its worktree."
    ),
    ("terms",): "fgraph terms lists the terms of the vocabulary with their meanings.",
    ("verify",): (
        "fgraph verify records the answer to the criterion of a completed work item, run on main."
    ),
    ("watch",): "fgraph watch follows the record live as the work moves.",
    ("tracker",): (
        "fgraph tracker keeps the items of the record in step with their counterparts "
        "in a tracker: it plans them, pushes them, lists what changed there and pulls it."
    ),
    ("tracker", "plan"): (
        "fgraph tracker plan prints, for each item, what its counterpart in the tracker would take."
    ),
    ("tracker", "push"): (
        "fgraph tracker push creates the counterpart of each Feature and work item in the "
        "tracker, with the type, state, tags, area and iteration the plan prints."
    ),
    ("tracker", "drift"): (
        "fgraph tracker drift prints what was changed in the tracker since the record "
        "last wrote it."
    ),
}
