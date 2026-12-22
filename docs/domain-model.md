# Domain model of the record

What a flowgraph record holds: the item types, what each carries, and how an
item moves. Agreed by the developer in conversation on 2026-11-20, remark by
remark; the open questions at the end are the agent's readings, not yet
confirmed. It replaces the model of board 1 (`docs/board-review.md`, group 1).

The commands of fgraph with their examples are `docs/reference.md`; the first
steps are `docs/quickstart.md` and `docs/agents.md` (U-0042).

## Levels

Containment is a typed `parent` reference, never inheritance: each type below
is its own type, with no base class and no generic node that carries a level.

| Level | Types | Holds | Stands alone |
|---|---|---|---|
| Top | `Feature` | Stories, Bugs, Spikes, Upkeeps; never Tasks | yes |
| Work item | `Story`, `Bug`, `Spike`, `Upkeep`, `Risk` | its Tasks | yes, or under one Feature |
| Bottom | `Task` | nothing | no: exactly one work item above it |

Standing alone is a value of `parent`, not a missing one.

## Work item types

A type exists because the work ends differently, never because of its size.

| Type | Is | Completed when |
|---|---|---|
| `Story` | new behavior | the behavior is on `main` |
| `Bug` | a behavior that fails | the fixed behavior is on `main` |
| `Spike` | a question to answer | the decision and the yes or no are written, the decision kept as a standing knowledge line |
| `Upkeep` | work that keeps the behavior and changes the inside | the behavior is proven unchanged on `main` |
| `Risk` | an event that may happen | with no Task, its decision and its answer, resolved, mitigated, accepted or occurred, are written (S-0319), occurred once a Bug or a Story is filed during it (S-0321); the decision of an accepted Risk alone is a standing knowledge line; with Tasks it is started by its id and lands with the answer mitigated alone, one of its Tasks at least completed (S-0320), or is closed with resolved, accepted or occurred, its unfinished Tasks removed (S-0327) |

A `Feature` groups work items toward one bigger outcome. It is not worked on
directly, so it holds no Task.

## Titles

| Title | On | Form | Example |
|---|---|---|---|
| outcome | `Feature`, `Story`, `Bug`, `Spike`, `Upkeep` | a directional verb, the target metric or behavior, the quantified shift or target state | Extend where fgraph finds its record from its own directory to any subdirectory |
| event | `Risk` | the event that may happen, as a statement | The push of main is refused by the host |
| output | `Task` | an action verb and its work object, with no arrow or target state | Add locate() to src/flowgraph/record.py |

An outcome title describes a measurable change in user behavior, business
value or system state, never the work done to get there:

```text
[Directional verb] + [target metric or behavior] + [quantified shift or target state]
```

| Change in | Example |
|---|---|
| user behavior | Cut the commands a developer runs to see the Tasks of a Story from two to one |
| business value | Raise the kinds of work a project tracks with fgraph from one to five |
| system state | Extend where fgraph finds its record from its own directory to any subdirectory |

A Task title names the action and its work object, with no arrow and no
target state; its result is written once, in `--output`, which says what is
there once the Task is completed -- it is there or it is not:

```text
[Action verb] + [work object]
```

| Result written in --output | Example title |
|---|---|
| an artifact created | Create src/flowgraph/task.py |
| an artifact changed | Add the start command to src/flowgraph/cli.py |
| a constraint held | Split src/flowgraph/story.py |

The outcome form is the developer's, given on 2026-11-20; the form of a Task
title is that of 2026-12-14 (S-0301#3). The examples are the agent's wording.

## Acceptance criteria

Every item states what must be true once it is completed, in the form its
work ends in.

| Kind | Count | Criterion |
|---|---|---|
| `Feature` | one or more | a statement of what the user experiences, free form |
| `Story` | exactly one | Given (initial state), When (action), Then (expected state) |
| `Bug` | exactly one | Observed (what happens), Expected (what we wish to see), Steps (the commands that reproduce it from an empty repository) and Seen on (what it was seen on: a version or a commit sha); a Bug filed before holds the first two alone |
| `Upkeep` | exactly one | Given / When, where the When already runs, and a Then, one state or as invariants or as cases, says it still holds |
| `Spike` | exactly one | a hypothesis, as a yes/no question, or a `Comparison`, two options or more compared on one measure or more, answered by one of its options (`Chosen`); `fgraph amend` moves a Spike in Backlog from one to the other |
| `Risk` | exactly one | a `Hazard`: Trigger (what is observed when it happens), Impact (what it costs then) and, where one is given, Response (what is planned while it is open); once completed an `AnsweredHazard`, the same and its decision and its answer, one of `resolved`, `mitigated`, `accepted` or `occurred`. A completed Risk that was never started has `started` `NEVER_STARTED`, no made-up time, and its file holds no `started` key; the Tasks it was closed with from Backlog are removed (S-0327) |
| `Task` | exactly one | Expected output: an artifact created, or a content change in a named artifact |

One example per kind:

- Feature: "A developer sees every work item of the project by bucket with
  one command."
- Story: Given a record with one Story in Backlog, When `fgraph start` is run
  on it, Then it is a `StartedStory` shown in InProgress.
- Bug: Observed: `fgraph --dir` given a file prints a traceback. Expected: it
  exits 2 and names the path. Steps: `fgraph --dir README.md status`. Seen on:
  `fgraph 0.37.0`.
- Upkeep: Given a directory holding `.fgraph/`, When `fgraph` runs there, Then
  it still uses `./.fgraph/` and exits 0.
- Upkeep, the whole suite: Given `main`, When `make check` runs, Then it still
  passes.
- Spike: "Can one file per item hold the record?"
- Task: created, `src/flowgraph/story.py`; or changed, `src/flowgraph/cli.py`
  gains the `start` command.

Notes:

- A Feature is broken down into Stories, as a rule of thumb one Story per
  criterion. A work item may name the criterion it realizes (S-0100), by its
  place in the list; the link is optional, so a Feature may hold work items
  whose criterion is none of its criteria. `fgraph show` of the Feature lists
  which criteria are met (S-0101).
- An Upkeep names the behavior that must still hold, never a test: the Upkeep
  may itself move or rename a test while the behavior holds.
- A Task's title is an action verb and its work object, with no arrow or target
  state; its expected output states what is there afterwards, so the Task is
  done or not done, never partly.

## Attributes

What each type carries in Backlog. The description is optional free text on
every type.

| Type | Attributes |
|---|---|
| `Feature` | id, outcome title, description, experience criteria, created |
| `Story` | id, outcome title, description, parent, realizes, complexity, Given / When / Then, created |
| `Bug` | id, outcome title, description, parent, realizes, complexity, observed, expected, steps, seen on, created |
| `Upkeep` | id, outcome title, description, parent, realizes, complexity, Given / When / Then, created |
| `Spike` | id, outcome title, description, parent, realizes, complexity, hypothesis, created |
| `Risk` | id, event title, description, parent, complexity, trigger, impact, response, created |
| `Task` | id, output title, description, parent, expected output, check, created |

`parent` is a Feature or standing alone for the five work items, and exactly
one work item for a Task.

`realizes` is the criterion of its Feature a Story, a Bug, an Upkeep or a Spike
under a Feature may name, by its place in the list counted from 1, the reading
of F-0013. Naming none is a value of it, as standing alone is one of `parent`,
never a missing field. It is set by `fgraph add --realizes N` and by `fgraph
amend --realizes N` or `none`, the latter in Backlog alone, and every move
carries it: the start, the block, the unblock, the completion and the removal
keep the criterion the item named. A work item that stands alone names none, so
a place given to one is refused. It is built by `make_criterion_place`, which
refuses a place below 1.

The `check` of a Task is the command that checks it, one text, optional. With
the development on (`development.enabled`) it is needed: `fgraph add task`
without `--check` is refused with exit 2 naming it. With the development off it
is refused, naming `development.enabled`. The one Task of a Spike is the
exception (S-0311): with no `--check` fgraph gives it the check that reads a
progress entry of that Spike that starts with "Proposed answer: ", built by
`spike_task_check` of `src/flowgraph/development/spike_task.py`, and it is a
guard; a Spike holds no second Task, one removed not counted. The Task of a Spike takes no
`--check`: a check given to it is refused, exit 2, with the line `fgraph: error: the Task of a
Spike takes no --check: fgraph writes its check, which reads its proposed answer`, before the
refusal of a check with the development off; `fgraph amend` of that Task with a check is refused
with the same line, and keeps the check. A blank one is refused where the Task
is built. A check whose shell words hold a bare `->` is refused, exit 2, with its
line, the shell reads a bare -> as a redirection into a file (B-0046, the decision
of the developer of 2026-11-30: refused at the write of
a check given, by `check_task_checked` and `check_task_amended` of
`src/flowgraph/development/task_check.py`, never by `make_check`, so a file that
holds one is still read and its Task still completed on that check); an arrow
inside quotes is taken. It is kept in the file of the work item, listed by `fgraph show`
under the Task, and carried by every move of the Task. A Task written before
holds none and is read as before. `complete` runs it (Persistence). An amend of
the Task in Backlog rewrites it (S-0144).

The check is the sum `TaskCheck = RedFirst | Guard | NoCheck` of
`src/flowgraph/task/check.py` (S-0190). `NoCheck` is the value of a Task added
with the development off, as `NoCommit` is of a completion without a commit.
`RedFirst` is a check that is meant to fail first; `Guard` is one meant to pass
on its first run, added with `fgraph add task --check COMMAND --guard`. `--guard`
with no `--check` is refused, `GuardError`: `a guard needs its check: --guard is
given with --check COMMAND`. An add with no `--guard` whose brief (title, output and
description) names only files under `development.test_paths` warns on stderr and names `fgraph amend T-0001 --guard`: the red proof takes those files from the commit given, so the check cannot show
red at `fgraph complete` (`src/flowgraph/parser/unguarded.py`). Every move carries the kind
of the check, and an amend keeps it. `fgraph show` lists `guard yes` under a guard, and its JSON and
the JSON of the brief give `guard`. A Task in Backlog is made a guard with
`fgraph amend T-nnnn --guard` (B-0156), or with the tool amend of fgraph mcp
given `guard` true (S-0288); its check is needed, and an amend keeps the kind of
the check it holds. There is no way yet to make a guard a plain Task again:
the Task is removed and added anew.

A Story, a Bug, an Upkeep, a Spike and a Risk carry a complexity: `low`, `medium` or
`high`, none when it is left out, the reading of S-0112. It is set by `fgraph
add` and by `fgraph amend`, the latter in Backlog alone, and every move carries it: the start, the completion and the removal
keep the complexity the item had. It is built by `make_complexity`, so any other
word is refused, exit 2, naming `low`, `medium` and `high`. It is not taken back
to none by an amend. A Feature and a Task carry none. Which model, or which
agent, a complexity maps to is read by whoever hands the work item to an agent
and stays outside fgraph.

A work item in any state also keeps its knowledge: the lines noted on it, in
the order noted. A line holds its kind, its text and the time it was noted; the
kind is one of three, a sum type: a finding records what was learned, a decision
what was decided, and a deviation a change to what a started item was agreed to
do: `fgraph amend` of a started item keeps one with the part it rewrites, and
`fgraph note` keeps one alone. A line may carry one
mark, a sum of three with no mark: standing, the line holds until a later line
supersedes it, and open, the line is not settled yet; a line of any kind takes
one. The mark is given when the line is noted and, as the line, never amended, but for
its side, set once by fgraph place; no command reads it, `fgraph show` (of an item or of its ref, `fgraph show S-0001#1`) and
`fgraph knowledge` list it. A line is live
until a later line supersedes it, whatever its mark: a line with no mark, a standing
one and an open one alike, the decision of the developer of 2026-11-23 (S-0104); a
superseded line stays superseded when the line that supersedes it is superseded in
turn; live is derived from the record and stored nowhere. The text says
something, so a blank one is refused where the line is built. A line is noted
with `fgraph note` in Backlog, started, Completed or Removed alike, and is never
amended or removed, but for its side, set once by fgraph place: it is added after
the lines the item keeps already. A line
is named by its ref, `<id>#<place>`, as `S-0001#2`, the place counted from 1
among every line of the item in the order noted (the reason of a work item removed with
`--about` or `--governs` is kept as a decision line of its own, with no mark, added at the
removal; one removed before holds none); it is stable because a line is
never amended or removed, but for its side, and each is added last. A later line supersedes an
earlier one by naming its ref, on any work item or Feature; the supersede is
kept on the later line and the earlier one is never rewritten, so a superseded
line stays in the record.

A work item also keeps its progress lines, in the order noted: each holds its
text, the time it was noted and, when it is of a Task, that Task. A progress
line says where the work stands -- a hand-off, a structure note, the red line of
a Task -- and is no knowledge line: a type and a table of its own, about no
term, governing no file, listed by `fgraph show` alone and never by `fgraph
knowledge`, `about`, `brief`, `graph` or `status`. It is kept in any state of
the work item and of the Task, and is never amended or removed (S-0143).

A completed Story, Bug or Upkeep also holds the answer of its closing once it
is verified, `NoVerification` before. It is its own fact, a `Verification` of the
completed work item and never a knowledge line: the answer, yes or no, the
text the run of its criterion printed and the time. The question per kind is
the one its criterion states: for a Story, does the Then hold on the trunk; for
a Bug, is the expected seen; for an Upkeep, does it still hold. A Spike is not
verified: it keeps its decision. The text says something, so a blank one is
refused where the answer is built. An item takes one answer: a second is
refused, never added or replaced. `fgraph verify` keeps it on a completed item
alone, so any other state is refused.

A work item in any state also keeps its relations, the references it names to
other work items. A relation is a typed reference stored on the item that names
it, as the `parent` is, never on the item it names: the other side is derived
by a view over the record, so a write is one file and the scope of a branch
holds. The relations of an item are one value with a field per kind of
relation, so a new kind is a new field. `depends on` is the work items of any
kind it waits for, none by default, each once, in the order given;
`filed during` is the one work item it was found during, none by default;
`amends` is the one completed work item whose landed behavior it changes, none
by default. A work item that names itself in any is refused where its relations
are built. The relations are listed in one table under Relations below.

A Feature keeps its knowledge lines as a work item does, in each of its five
states, and they stay on it through every move and every amend. A Task keeps
no knowledge line: what a Task learns is noted on its work item. A Task takes a
progress line, kept on its work item and naming the Task; a Feature takes none.

## States are types

The state of an item is its type, so an item carries only what its state
needs. The same five exist for `Story`, `Bug`, `Spike`, `Upkeep` and `Task`;
`Story` is shown.

| Type | Bucket | Adds |
|---|---|---|
| `Story` | Backlog | the attributes of its kind, above |
| `StartedStory` | InProgress | started, the agent it is handed to or `NoAgent` |
| `BlockedStory` | InProgress, shown as blocked | reason, since, waiting on |
| `CompletedStory` | Completed | completed on, evidence, the agent it had or `NoAgent` |
| `RemovedStory` | Removed | removed on, reason, superseded by or `NoSuccessor`; with `--about` or `--governs` the reason is also its last line of knowledge, a decision with a ref and no mark |

None is a value of each of these, never a missing one (U-0035): the agent is an
`Agent` or `NoAgent` (`src/flowgraph/work_item/agent.py`), the answer of the
closing of a completed one a `Verification` or `NoVerification`
(`src/flowgraph/work_item/verification.py`) and what supersedes a removed one a
`WorkItemId` or `NoSuccessor` (`src/flowgraph/work_item/id.py`), as the
evidence is a `Commit` or `NoCommit` and the parent a Feature or standing
alone. No state holds a field that is None for a phase, and a file holds the
key `agent`, the table `verified` and the key `superseded_by` only when there
is one, as before.

A `RemovedStory` reached from a `StartedStory` or a `BlockedStory` holds no
started time, no agent and no block: its completed Tasks are kept and its
others are each a `RemovedTask` (S-0148).

fgraph prints the four buckets in kebab case -- backlog, in-progress, completed, removed -- in
every text and every JSON document, the developer's decision of 2026-11-23 (S-0137). A bucket
is never stored: an item file holds its state, backlog, started, blocked, completed or removed.

The five of a Task are `Task`, `StartedTask`, `BlockedTask`, `CompletedTask`
and `RemovedTask`; the last adds removed on and reason, with no superseded by
and no started time or block (S-0147).

`CompletedSpike` also adds the decision, which answers its hypothesis, and the
answer, yes or no, which a Spike completed before it was taken holds as `NoReply`. A Spike
completed from `S-0262` also keeps its decision as a standing knowledge line of its own, with
a ref, the terms of `--about` and the files of `--governs`; one completed before keeps none.

A kind whose criterion and payload match another's shares its state types and
names them as its own: `Story` and `Upkeep` are both `WorkItem`, told apart
by the kind on their id (Persistence).

A `Feature` has a state of its own too, the developer's words of 2026-11-21
(Persistence): a Feature is to its work items what a work item is to its
Tasks. Its five states are built, each a type that carries what it needs and
nothing else:

| Type | Bucket | Adds |
|---|---|---|
| `Feature` | Backlog | the attributes of a Feature, above |
| `StartedFeature` | InProgress | started |
| `BlockedFeature` | InProgress | started, blocked since, reason, waiting on |
| `CompletedFeature` | Completed | completed, the commit or none |
| `RemovedFeature` | Removed | removed on, reason |

A `BlockedFeature` is reached from a `StartedFeature` alone and goes back to
it, as a `BlockedTask` does (S-0056). A `CompletedFeature` is reached from a
`StartedFeature` or a `BlockedFeature`, with the completion of its last work
item (Persistence). A `RemovedFeature` is reached from a `Feature`, a
`StartedFeature` or a `BlockedFeature`, and holds no started time and no
block; its work items in Backlog, and the Risks under it, are removed with it (S-0058,
S-0125, S-0326, Persistence). A `Feature` that was never started keeps the
bucket its work items derive, Completed among them.

- A bucket is derived from the type; it is never a stored field.
- Blocked is not a bucket: a blocked item stays in InProgress and shows as
  blocked.
- Removed stands apart from the flow and keeps what dropped out, with its
  date and reason. Nothing is deleted. `fgraph status` lists the heading
  Removed after Completed only when an item is removed, each with its reason, a Risk
  among them (S-0318).
- Cycle time and age are derived from the dates, never stored.

## Direction

```text
Backlog --start--> InProgress --complete--> Completed

Removed: apart, reached by remove
```

| Move | From | To |
|---|---|---|
| start | `X` | `StartedX` |
| block | `StartedX` | `BlockedX` |
| unblock | `BlockedX` | `StartedX` |
| complete | `StartedX` | `CompletedX` |
| remove | `X`, `StartedX`, `BlockedX` | `RemovedX` |

Completed and Removed are terminal, and no move goes backwards.

A Task moves by `remove` inside a started work item alone, from `Task`,
`StartedTask` or `BlockedTask` to `RemovedTask`; a removed Task takes no move
(S-0147, Persistence).

A Feature moves by `start`, `Feature` to `StartedFeature`, and its start
starts its first work item with it; and by the completion of its last work
item, `StartedFeature` to `CompletedFeature`, in the write that completes
that work item. No command completes a Feature by itself (Persistence). The
completion of any other work item of a `StartedFeature` leaves it as it is
and starts the next work item of it, `WorkItem` to `StartedWorkItem`, in
that write (Persistence). A Feature moves by `block` and `unblock` as a Task
does, `StartedFeature` to `BlockedFeature` and back; a `BlockedFeature`
starts no work item, is completed by its last one as a `StartedFeature` is,
and its unblock starts its next work item when none is started
(Persistence). A Feature moves by `remove`, `Feature`, `StartedFeature`
or `BlockedFeature` to `RemovedFeature`, and its remove removes each work
item of it in Backlog with it, `WorkItem` to `RemovedWorkItem`, in that
write, its completed ones left as they are; a `RemovedFeature` takes no
move (Persistence).

## Order

The Backlog is a queue: the order work is to be pulled in, across every kind
of work item. The developer said so on 2026-11-21.

- A work item joins the end of the queue when it is added.
- A Feature holds a place of its own in the Backlog and joins the end when it
  is added, the developer's words of 2026-11-21: a Feature is part of the
  Backlog, ordered as the others and not riding on its work items. Until it
  is placed it is listed after what the queue places, among the work items
  nobody placed by its created time; added at one time with a work item it
  follows it, and Features added at one time are listed by number.
- `reorder` puts one item of the Backlog right before another, and the queue
  places a Feature as it places a work item: `reorder` takes the id of a
  Feature on either side, `fgraph reorder F-0001 --before S-0001` as `fgraph
  reorder S-0001 --before F-0001`. It is not a move: the type of the item
  stays, only its place changes.
- A work item under a Feature is listed on no line of the Backlog (below), so
  it holds no place among the lines. It is reordered among the work items of
  its Feature alone, the reading decided when S-0051 was ordered: `reorder`
  puts it right before another work item of the same Feature, both in
  Backlog, whatever the bucket of the Feature. That order is the one the work
  items of the Feature start in: `fgraph start` of the Feature starts the
  first of them (Persistence). `fgraph show` of the Feature lists its work
  items in Backlog in it, in the places they hold by kind and number among
  the others; no other view shows it.
- The queue is its own aggregate, apart from the items: it places work items
  and Features by id, each once. One nobody placed follows the placed ones in
  the order it was added; those added at one time, a work item by kind and
  number, then a Feature by number.
- A work item that leaves the Backlog leaves the queue with it, and so does a
  Feature: the other buckets are not listed by the queue.
- `fgraph status` counts every work item that can start now,
  within `[development] parallel` and `limits.started` (S-0205; S-0110, which
  takes over S-0108 and replaces the reading of S-0086 that marked the next to
  start alone). The text marks no such line: a line of the Backlog that can
  start carries none, `[N T]` telling a planned line and `[]` one that is not, and which lines can start is read from
  `can_start` of the JSON, from the more-line and from `fgraph start` with no id.
  The developer dropped the mark of a line that can start, the equals sign, on
  2026-11-24 (S-0152). The places are
  `parallel` less the work items started, those under a Feature counted. The
  first to take them are the work items in Backlog of a started Feature that
  are not blocked and wait for nothing, the started Features in the order
  InProgress lists them and the work items of each in the order its start
  takes them; then the lines of the queue that `fgraph start` would take, in
  the order of the queue: a work item that waits for nothing, or a Feature
  whose first work item in Backlog waits for nothing (Depends on), which takes
  one place. A line that waits is skipped, and the limit, not a dependency,
  leaves out the rest. A Feature holding no work item in Backlog, a blocked
  Feature and one never started give none. With `parallel` left out every one
  that waits for nothing can start; with the development off the next to start
  alone, the first such line of the queue, as before. With the development on
  a line can start only once planned (S-0127): a work item holds a Task, a
  Feature needs Tasks on its first work item alone, the first in start order of
  its Backlog (a later one is refused at its own start), under a started Feature
  as in the Backlog; with `development.driver` agent planned also means each work
  item holds a complexity (S-0129), and with the driver a developer the Tasks
  alone decide; a line not planned reads `[]`. With the
  development off the Tasks are not read. The more-line of the Backlog reads
  `... N more`, then `M can start` and `next ID` each on a line of its own: M counts every item of the Backlog that can start, shown
  or left out, and ID is the first of them, the next to start, shown or hidden; with nothing that
  can start it reads `... N more` with no count and no next. The JSON holds `can_start` and
  `next_to_start` as before (S-0195). What `fgraph status` and `fgraph watch` name as able to
  start is held to `limits.started`, the started work items with a blocked one not counted, as
  well as to `development.parallel`; `limits.agent` is not read by them, `fgraph start` with no
  id never being refused for it (S-0205). A line whose work item names a file that a started or
  blocked work item names, outside `development.shared_paths`, is named by neither `can_start` nor
  `next_to_start`, since `fgraph start` would refuse it for that file (B-0132). It is a view of
  `fgraph status` and `fgraph watch`: no `next` command exists. The view holds
  it as data on the row, beside what the row waits for.
- Under `limits.started`, 3 when it is left out and `development.parallel` is not set,
  `fgraph status` and `fgraph watch` head In Progress with the work
  items started against it, `In Progress (2/3)`, a blocked one not counted, and show on each work
  item of the bucket the whole days since its start, `3d`, `0d` on the day it started, after its
  Tasks count, read from the record and the clock; with the limit lifted by `all` or left to `development.parallel` nothing is shown. The
  JSON and its keys are unchanged, and `fgraph context` shows neither (S-0217).
- `fgraph status --board` prints Backlog, In Progress and Completed side by side, one line per item,
  `id  title` cut to the column, headed as status heads each bucket, Removed and the Inbox left out,
  the first lines of each by the `status.*` cuts and `... N more`; a column is `(width - 6) // 3`
  wide, the board needs 66 columns and on a narrower terminal the list of status follows the line
  `board needs 66 columns, has 50: as a list`. `fgraph watch --board` is
  the same text under the head line of a frame. No key of the JSON or of the configuration changes;
  Features nested, marks and the Inbox are later slices (S-0218).
- `fgraph start` given no id starts the first of them (S-0121, the decision of
  the developer of 2026-11-23: the first line of the Backlog that can start).
  The id is read from the rows of status before the checks
  of a start run, so every refusal of a start names it, the one that holds a
  start to main among them. The rule is written once, in
  `src/flowgraph/status/next.py`, and `src/flowgraph/status/top.py` reads it. The
  same cases as the paragraph of docs/reference.md hold, the development off and on. The two
  refusals, exit 2 and nothing written: `nothing to start: the Backlog is empty`
  and `nothing to start: no line of the Backlog can start now, fgraph status
  marks none -- fgraph start {first} says why its first line cannot`. A start
  that names its id is unchanged.
- A reorder names two items in Backlog; one that is not there, or the same
  one twice, is refused. A Feature in progress, completed or removed is not
  in Backlog, and is refused as a started work item is:
  `F-0001 is not in Backlog`.
- A reorder across a Feature is refused, naming the work item under a Feature
  and that Feature: a work item under a Feature put before an item outside it
  -- a work item standing alone, a Feature, its own among them, a work item
  of another Feature -- or such an item put before it:
  `S-0002 is under F-0001: it is reordered among the work items of F-0001
  alone`. When each of the two is under another Feature it names the one
  moved.
- A text that is neither a work item id nor a Feature id is refused naming
  both: `'T-0001' is no Story, Upkeep, Bug, Spike or Feature id`.
- Completed is listed the last completed first, the developer's decision of
  2026-11-21: by the completed time each work item holds, so the newest
  landing is on top; those completed at one time, by kind and number.
- InProgress is listed the last started first, by the same decision: by the
  started time each work item holds; those started at one time, by kind and
  number. A blocked Task does not move its work item in the list, and a
  blocked work item keeps the place its started time gives it, listed once
  (S-0138).
- A Feature is placed in those two buckets among the work items that stand
  alone. A completed Feature is placed by its own completed time, that of the
  completion of its last work item (S-0054). Any other is placed by a time of
  its work items: one never started that is derived Completed by the
  completed time of its last completed work item; under InProgress by the
  started time of its last started one, and while none is started by the
  completed time of its last completed one. A Feature with neither time, as
  one never started whose work items are all removed, derived Completed, is
  placed by its created time. At one time with a work item it follows it, and
  Features of one time are listed by number.
- Removed is listed the last removed first, as InProgress lists the last
  started and Completed the last completed, the developer's request of
  2026-11-23 (S-0122); a removed work item of a Feature that is not removed
  keeps its own line there, placed by its removed time; a removed Feature is
  placed among the work items by the time it was removed (S-0058 listed the
  Features after them, by number); items removed at one time are listed by
  kind and number, the work items before the Features. The row of a work item
  holds its removed time for this (`src/flowgraph/work_item/views.py`) and the
  JSON gains no key. A removed Feature is one line in place of its work
  items, as a Feature is in any bucket, so the work items under it are on no
  line of their own, those removed before it too; the completed ones of a
  removed Feature are on no line either, and its show lists them Completed
  (Persistence).
- `fgraph status` and `fgraph context` list the open Risks in a block, Risks (n), above the
  Backlog and below the Inbox, as filed, the first 5 then `... N more`, `status.risks` setting
  the count and `--all` lifting it, the JSON keeping every open Risk (S-0318, the decision
  F-0055#1; the cut S-0357). An open Risk stays in the backlog bucket and is no line of the Backlog:
  it is read from the store apart from the rows the buckets list, so it is in no count, no
  `can_start` and no next to start, and `fgraph start` with no id never takes it. A removed
  Risk is a row of Removed, and a completed one a row of Completed with its answer in the place
  of a commit, `R-0001  accepted  title`, its flow none as it was never started (S-0319). A
  started Risk is a row of InProgress, counted by `limits.started` and `development.parallel` as
  any started item (S-0320).
  A frame of `fgraph watch` holds the block, whatever `watch.buckets` names, as `fgraph status`
  prints it (S-0325); a completed Risk is no work item of the progress of its head.
- `fgraph status` lists the top of each heading, the developer's decision of
  2026-11-21. The tops are those of the configuration, the developer's decision
  of 2026-11-23 on S-0136: `status.backlog`, `status.in-progress`,
  `status.completed` and `status.removed` each take a count of lines of 1 or
  more, or `all`, and left out they are 5, `all`, 5 and 5; a flag of the command
  wins over a key for that run. With no key InProgress has no top: it lists
  every item of InProgress (S-0132, the developer's frame of 2026-11-23), each
  started work item under its Feature when it has one, with the Task being
  worked below it. Completed and Removed keep the first five, in the order each
  is listed in, then one line `... N more` for the N it does not list. The
  Backlog lists its first five lines (S-0357; its first line alone until then, the
  developer's decision of 2026-11-23, S-0130), then the lines `... N more`, `M can start` and `next ID` (S-0202), N the lines
  it does not list, M the items of the whole Backlog that can start, shown or not, and ID the
  first of them, the next to start (S-0195). The count beside the heading stays that of
  all its items, and a heading with no more than its top has no such line.
  `fgraph status --backlog` lists the whole Backlog and leaves Completed and
  Removed short; `fgraph status --all` lists every line of every bucket. A
  Feature is one item of its bucket: it counts once toward the top of the
  heading and once beside the heading (Persistence). Until the Features were
  listed inside their buckets they had a heading of their own, with a top of
  its own.
- `fgraph status` lists a work item under InProgress with its progress, the
  developer's decision of 2026-11-21: `<completed>/<all> T`, its Tasks
  completed of all it holds, between its id and its title, written as board
  1's watch writes it -- `S-0001  1/3 T  <title>`. A started or a blocked
  Task is not completed; a removed Task is not counted, so one Task left
  beside two removed reads `S-0001  0/1 T  <title>` (S-0147). A work item in
  Backlog is listed with the count of its Tasks in brackets between its id and
  its title, `S-0001  [3 T]  <title>`, and `S-0001  []  <title>` when it holds
  none, the developer's frame of 2026-11-23 (S-0131) -- a count, not a progress,
  since no Task of it is started; the lines of Completed and Removed carry
  neither, and the line of a Feature keeps `N/M W`. The JSON does not change: a
  work item holds its progress and its tasks already. The Tasks are those the record status reads holds: the row of a
  work item is read with its Tasks, each with its state.
- A blocked work item is listed under InProgress as a started one is, marked
  `!` before its id, with what it waits on and why on a line of its own below it,
  under its id (S-0138): `! S-0001  0/1 T  <title>`, then
  `  waiting on <what>: <reason>`, its agent in
  brackets before its title when it has one and its Tasks being worked under
  it. The rule is one for every line, the developer's decision of 2026-11-23 on F-0017
  (S-0135): what a line adds is put below it, aligned with the id of who has it, as a line of
  its own, so the line ends with its title, and the JSON does not change. Under a Feature the
  same two lines stand two columns further in. It is not
  marked `@`, whatever its Tasks, and it takes a place of
  `development.parallel` in the places that can start, as a started one does,
  and is not counted against `limits.started`.
- Under a work item of InProgress `fgraph status` lists each Task of it being
  worked, the developer's decision of 2026-11-21, after board 1's watch: the
  started Task as `    => T-0001  <title>`, and a blocked one as
  `    !  T-0002  <title>`, then `       waiting on <what>: <reason>` under its id, in
  the order the file holds them (S-0084: the words name the reason of the block beside what
  it waits on; with an empty reason the `: <reason>` is left out, as before). A Task in Backlog,
  completed or removed is not listed. A Task line belongs to
  its work item: it does not count toward the top of the heading, nor in
  the count beside it.
- `fgraph status` marks `@` a started work item that holds a Task with every Task
  completed, as ready for review, the reading of S-0114: the mark stands in the first
  column of its line, beside `~`, `!` and `=>`, alone in InProgress or under a
  started Feature, with the development on or off, and `fgraph watch` shows it the same.
  The marks are `@`, `~`, `!` and `=>`, the set the developer chose on 2026-11-23 from
  three (S-0139), less the mark of a line that can start (S-0152): a greater-than sign at the start
  of a line pasted into Markdown opens a quote and a
  question mark is special in a search by a regular expression, and these are neither; the JSON carries
  `can_start` and `ready_for_review` and no mark, so a client that reads it is not touched.
  It is read from the rows as status reads them, from the worktree of the work item with
  the development on, derived at each listing and kept in no file, so no field of a row
  holds it. A work item with no Task is not marked, nor is one whose Task is in Backlog,
  started or blocked, nor a completed one; the line of a Feature carries no mark. A removed
  Task counts neither way: a work item whose Tasks left are each completed is marked, and
  one whose every Task is removed is not (S-0147). With no key InProgress has
  no top, so the next sentence holds only where `status.in-progress` sets a
  top: a line that can start which the top leaves out is listed
  after it, apart from the count of those more, in InProgress; in the Backlog the more-line counts as M every line that can start,
  shown or not, and names the first of them as next on a line of its own: `... N more`, then
  `M can start`, then `next ID` (S-0202: the request of 2026-12-01 asked for each in its own category).
- Under a Feature of InProgress `fgraph status` lists each started work item
  of it, the developer's words of 2026-11-21 -- a Feature is to its work
  items what a work item is to its Tasks: the work item as one of InProgress
  is written, with its progress and under it its Tasks being worked, two
  columns further in -- `    S-0001  1/3 T  <title>`, then
  `      => T-0001  <title>` -- the last started first. Those lines belong to
  the Feature: they count neither toward the top of the heading nor in the
  count beside it. A completed work item of a Feature in progress stays listed under it,
  after the started ones and those that can start, in the order `fgraph show` lists them,
  as `    S-0001  2/2 T  <title>`: its id, its Tasks completed of all and its title, with no
  commit and no Task below it.
- `fgraph status` marks a Feature blocked while a started work item of it
  holds a blocked Task (S-0055), the developer's words of 2026-11-21, "a
  Feature can be blocked, or gets blocked when its child work item is
  blocked": `!` in the first column of its line, before its id, which stays
  in its column, the line ending with its title and `waiting on <what>: <reason>` on a line
  of its own below it, under its id, as the words of a blocked Task stand --
  `! F-0001  1/3 W  <title>`, then `  waiting on <what>: <reason>`. What is waited on, and why, is that of the first blocked
  Task of its started work items, in the order they are listed under it and the file of each holds
  its Tasks. The mark is derived at each listing from the rows status reads
  and kept in no file: no state of the Feature or of the work item holds it,
  and it is gone with the unblock of the Task. A started Task beside the
  blocked one does not lift it, decided when S-0055 was ordered: the Feature
  is marked as long as such a work item holds a blocked Task. The lines of
  the work item and of its blocked Task under it stay as they are, a Feature
  without such a Task is listed as before, and each of the two lines is cut to the width
  as any other (below). A child work item is blocked when it holds a blocked
  Task, and when it is blocked itself (S-0138, on the developer's word on
  B-0025, which reverses the reading that a block of a work item was shown
  and not taken): a started Feature is marked `!` by a blocked work item
  under it too, with what that work item waits on and why. Its own block
  comes first, then that of a work item, then that of a Task, each work item
  in the order listed with its own block before that of its first blocked
  Task. A Feature never started whose work item was
  started before a Feature had a state (Persistence) is marked the same way,
  since the mark reads the started work items listed under the Feature and
  not its state; one never started that holds a blocked work item is in
  InProgress, as one holding a started work item is.
- `fgraph status` lists a `BlockedFeature` under InProgress with the same
  look (S-0056): `!` before its id, the line ending with its title and
  `waiting on <what>: <reason>` on a line of its own below it, under its id,
  `! F-0001  0/1 W  <title>`, then `  waiting on <what>: <reason>`. Here
  what is waited on, and why, is that of the Feature, read from its state and
  kept in its file
  (Persistence). The block of the Feature itself comes before that of a Task
  of its work item: while both are blocked the line of the Feature names
  what the Feature waits on, and the line of the Task under it what the Task
  waits on. `fgraph show` of a `BlockedFeature` lists its bucket as
  `InProgress, blocked`, then `reason` and `waiting on`, as it lists a
  blocked Task.
- On a terminal `fgraph status` cuts each line longer than the terminal is
  wide to that width, ending it with `...`, the developer's decision of
  2026-11-21, after board 1's watch; written to a pipe or a file every line
  is whole. So that the cut keeps it, a completed work item is listed with
  its commit before its title, `S-0001  677f9b0  <title>`, and one completed
  without a commit with its id and its title alone (Evidence); a completed
  Feature holds its commit there too, right after its id,
  `F-0001  677f9b0  <title>`, with no count of its work items (S-0134,
  Persistence); the reason of a removed
  one is on a line of its own below it, cut apart from it. Only status is cut, and a frame of watch
  with it. The width is an effect: `run()` takes it as a callable, none when
  the output is no terminal, and `main()` reads it from the terminal.
- `fgraph watch` follows the record live, the developer's request of
  2026-11-21, "file a story for a fgraph watch command", after board 1's
  watch: until then the live view took two commands, `watch` around `fgraph
  status`, and status then wrote to a pipe and cut no line. Four readings
  were decided when its Story was ordered. A frame is its own (S-0105, the
  developer's decision of 2026-11-23 narrowing it to two things): a head
  line, `N/M W  <time>`, the work items of the record completed of those it
  holds, counted from the rows status lists so a Feature counts its own and
  a removed one is not held, then the time of the frame as the clock of the
  run gives it, then `record: <path>`, the .fgraph the run reads (S-0201); under it what `fgraph status` lists, read anew from the
  record each time with the configuration it holds then, for the buckets that configuration names (S-0136). The
  head is computed in `src/flowgraph/status/frame.py` from the rows and a
  time given to it, the clock an effect `run()` takes as a callable, as the
  width is. Watch writes a frame, waits
  and writes the next, every 5 seconds or every `-n SECS`, a part of a
  second too. Each line is cut to the width of the terminal as status cuts
  it, the width asked for again at every frame. `--all` lists every item and
  `--backlog` the whole Backlog, as on status; a frame lists the buckets
  `watch.buckets` names, in the order of the flow, and by the counts the
  `[status]` keys set, `--all` listing every line of those buckets. It ends after `--count N` frames with exit 0, no wait after the
  last; without a count Ctrl-C ends it, with exit 0 and no traceback, since
  that is how a watch is left. A `-n` or a `--count` that is no positive
  number is refused with exit 2 before a frame is written.
- On a terminal a frame of watch replaces the one before it: it opens with
  the sequence that puts the cursor home and clears the screen, written only
  when there is a width. Written to a pipe or a file the frames follow each
  other, every line whole. The wait between two frames is an effect: `run()`
  takes it as a callable, one that returns at once by default, and `main()`
  binds it to `time.sleep`.
- A frame of watch names the record it reads, the developer's request of
  2026-12-01 (S-0201): its second line is `record: <path>`, the `.fgraph` the
  run reads, the record of main, on main and in a worktree of a work item
  alike. `fgraph status` and `fgraph context` print no such line.
- The notes of local/inbox above the Backlog (S-0204, the developer's request of
  2026-12-01): `fgraph status`, a frame of `fgraph watch` and `fgraph context` list
  `Inbox (n)` and then the name of each note, sorted, the first 5 then `... N more`
  (`status.inbox`, S-0357, replacing the rule that it lists every note), above the
  first bucket. In a worktree of a work item, `fgraph status`, a frame of
  `fgraph watch` and `fgraph context` each list the notes of local/inbox in the
  checkout of main. Nothing shows when it is absent or empty, and the JSON of
  status holds no such key. `fgraph init` keeps local/ out of git by a line of the
  `.gitignore` of the repository.

## Amendment

The wording of a work item can be corrected while it waits: a work item in
Backlog is amended through `fgraph`. Agreed by the developer on 2026-11-21.

- `amend` rewrites the title, the description and the parts of the criterion
  -- Given, When, Then -- one alone or several together. A part it does not
  name stays as it was.
- Its complexity is a part too, the reading of S-0112: `--complexity high`
  gives it in place of the one it had, in Backlog alone, alone or beside the
  other parts. A word that is none of `low`, `medium` and `high` is refused,
  exit 2, nothing written; an amend does not take it back to none.
- It is not a move: the type of the item stays, and so do its id, its created
  time, its Tasks and its place in the queue.
- Each part goes through the constructor an `add` uses, so a blank title or a
  blank part of the criterion is refused. The description of a work item is
  optional free text: a blank one clears it; a Spike's description is refused unless
  it holds both lines, `falsified by:` and `budget:`, at the add and at an amend.
  The description of a Task is unchanged.
- A Risk is amended by its title, its description, its complexity, its parent, its terms, what it
  depends on and its trigger, its impact and its response (S-0326); a blank trigger or impact is
  refused and a blank response clears it, a part of another form of criterion and a criterion it
  realizes are refused naming it.
- An amendment that names no part is refused.
- Only a work item in Backlog is amended: a started or blocked one is amended
  with its deviation, a completed or removed one refused.
- A started or blocked item is amended with `--deviation TEXT`, the change to
  what it was agreed to do (S-0145). The line is one knowledge line of kind
  deviation, built by the constructor `fgraph note --deviation` goes through,
  about no term and governing no file, and saved with the item whole: one
  commit, `fgraph: amend S-0001 in the record`, and the amend still says
  `amended S-0001`.
- The parts taken once started are the title, the description, the parts of
  the criterion and the terms; the complexity, the parent and what it depends
  on are of the Backlog alone, refused with their line, `S-0001 is started:
  its complexity, its parent and what it depends on are amended in Backlog
  alone`. A blocked item counts as started.
- Two lines of `DeviationError` refuse it: without the text, `S-0001 is
  started: amend it with --deviation TEXT, what changes in what it was agreed
  to do`; with it for an item in Backlog, `S-0001 is in Backlog: it has no
  agreed plan to deviate from -- amend it without --deviation`. A deviation
  alone is `fgraph note`; a started or blocked Task takes one with its
  description, kept on its work item, and a Task in Backlog given one is
  refused as a work item in Backlog is.
- With the development on, a started work item is amended in its worktree,
  one commit of its branch, and refused on main naming that worktree; a
  started Feature is amended on main.
- Its parent is a part too, the reading of S-0059: `--parent F-0001` puts the
  work item under that Feature and `--parent none` takes it out to stand
  alone, alone or beside the other parts. It is still no move of the work
  item: its id, its created time and its Tasks stay, and so does its entry in
  the queue, which then orders it where its new parent reads it
  (Persistence).
- The Feature it is put under takes it by the one rule `fgraph add --parent`
  follows too (B-0016): a Feature in Backlog, started or blocked, never one
  completed or removed, `S-0003 cannot be put under F-0001: F-0001 is
  completed already`. The one it is taken out of is in Backlog, as the work
  item is: one that is started, blocked or completed is refused naming the
  work item and the Feature, `S-0002 cannot be taken out of F-0001: F-0001
  is blocked`. The one it is put under is read first, so a move from one
  Feature to another names that one when both refuse. A Feature the record
  does not hold is refused, `no Feature F-0009 in the record`, and so is a
  text that is neither a Feature id nor `none`, naming both, `'None' is
  neither a Feature id nor none: a Feature id is F- and a number`. Nothing
  is written then, the other parts named beside it neither.
- A parent that is the one the work item has moves it nowhere: no Feature is
  read and the amend is taken, as one that rewrites a part to the text it
  has.
- The criterion it realizes is a part too, the reading of S-0100: `--realizes
  N` gives it in place of the one it had, and `--realizes none` takes it away,
  in Backlog alone, alone or beside the other parts. It is refused, exit 2,
  nothing written: for a work item that stands alone, `--realizes names a
  criterion of the Feature a work item is under: this one stands alone`; for a
  number the Feature does not have, `F-0001 has no criterion 3: its criteria
  count from 1 to 2`; for `0`, `a criterion is counted from 1: 0 is below 1`;
  for a text that is neither, `--realizes 'two' is neither the number of a
  criterion nor none`; and for a Feature id, `F-0001 has no realizes`, as for
  any part of a work item. An amend to another parent, or to none, drops the
  criterion it had unless `--realizes` is given with it, which is checked
  against the Feature it is put under.
- A Feature in Backlog is amended too, the reading of S-0057: `amend` of its
  id rewrites its title, its description, its criteria and its terms (`--about`),
  one alone or several together, and a part it does not name stays as it was.
  `--criterion`
  is given once per criterion, as an `add` takes it, and the ones given
  replace the ones the Feature had, whole: none is added to them and none is
  rewritten alone. Each part goes through the constructor an `add` uses, so a
  blank title or a blank criterion is refused and a blank description clears
  it. The criteria given replace the list and no work item is written: a work
  item keeps the number it names and so names the criterion now at that
  place, and a number past the end names none of the criteria, which `fgraph
  show` of the work item says. A completed work item is the exception: an
  amend that would put another text at the place it realizes is refused with
  `RealizesError` (`check_realized_kept`, `src/flowgraph/feature/realizes.py`),
  so a criterion a completed work item realizes is neither reworded, moved nor
  removed; a work item in Backlog or started is refused when the amend would
  take its criterion away, and may have it reworded at its place; a removed one
  is not asked.
- It is no move of the Feature: its state stays, and so do its id, its
  created time, its work items and its place in the queue, which the amend
  never writes. It is one write of the file of the Feature, committed as
  `fgraph: amend F-0001 in the record`, made where a Feature is written: on
  the branch of a work item it is refused, as every write of a Feature is.
- A Feature is amended by its own state as a work item is: a started or
  blocked one with its deviation, the same change, refused without it with
  the line `F-0001 is started: amend it with --deviation TEXT, what changes
  in what it was agreed to do`; a completed one is refused, `F-0001 is
  completed already`. An
  amendment that names no part is refused, and so is a Feature the record
  does not hold. The parts of a work item are not those of a Feature:
  `--given`, `--when`, `--then`, `--observed`, `--expected`, `--steps`, `--seen-on`,
  `--hypothesis` and `--parent` given to one are refused naming them, `F-0001 has no given,
  then: a Feature is amended by its title, its description, its criteria and its terms`,
  and `--criterion` given to a work item is refused the other way round,
  `S-0001 has no criteria: only a Feature states them`. Nothing is written
  then, the other parts named beside it neither.
- A Task in Backlog is amended too, the reading of S-0144: `amend` of its id
  rewrites its title (`--title`), its output (`--output`), its check
  (`--check`) and its description (`--description`), one alone or several
  together, each through the constructor an `add` uses, so a blank title,
  output or check is refused and a blank description clears it. It is no move
  of the Task: its id, its created time, its state and its place among the
  Tasks stay. It is one write of the file of the work item that holds it,
  saved whole.
- The work items that take it are those that take a new Task: one in Backlog,
  started or blocked; a completed or a removed one refuses. A started or
  blocked Task takes `--description` with its deviation (B-0052); a started one
  takes `--output` with its deviation too (B-0183) and refuses its title and its check, as
  `T-0001 is started: its title and its check are amended in Backlog alone`; a blocked one
  refuses its title, its output and its check, as
  `T-0001 is blocked: its title, its output and its check are amended in Backlog alone`;
  a completed Task stays refused, `T-0001 is completed already`. A part that is no part
  of a Task is refused naming it, `T-0001 has no then: a Task is amended by
  its title, its output, its check, its guard and its description`, and `--output` or
  `--check` given to a work item the other way round, `S-0001 has no output:
  only a Task states them`. An amendment that names no part is refused, `amend
  rewrites no part of T-0002: name one`. Nothing is written then.
- Its check follows the add of a Task: with the development off a check given
  is refused in the words of the add, `a Task takes no --check: the
  development is off -- set development.enabled = true in <file>`; with it on
  a check given is kept, but a Task of a Spike refuses it with the line of the add; and none
  is asked of an amend that names none, since
  an amend keeps the parts not given; an amend that gives a check with a bare
  `->` is refused the same way, while an amend of another part keeps the check
  the Task had. It is committed as `fgraph: amend T-0001
  of S-0001 in the record`. With the development on a Task in Backlog of a
  started work item is amended in the worktree of that work item and refused
  on `main` naming it, as every write of its Tasks is.

## Depends on

A work item depends on the work items it waits for, the reading of S-0066:
`fgraph add --depends-on ID` and `fgraph amend --depends-on ID` of a work item
in Backlog, once per work item, of any kind. An amend replaces the ones it had,
and `--depends-on none` alone takes them all away.

- It refuses the start, not the work: `fgraph start` of a work item in Backlog
  exits 2 while one it depends on is not completed, naming each with its
  bucket, `S-0002 cannot start: it depends on S-0001, in Backlog`; several are
  listed one after the other, `S-0003 cannot start: it depends on S-0001, in
  Backlog; S-0002, in InProgress`. It stops refusing once each is Completed.
  A work item it depends on that is removed is not completed, so it is named,
  `in Removed`, until the depends on is amended.
- The start of a Feature starts its first work item and the completion of a
  work item starts the next one of its Feature, so both are refused as that
  start is: `F-0001 cannot start: its first work item S-0002 cannot start: it
  depends on S-0001, in Backlog`. A completion stands and says it on a line of
  its own, `not started: S-0003 cannot start: it depends on S-0001, in
  Backlog`, as for any next work item that cannot start.
- The ids are checked at the write, and the write is refused with exit 2,
  nothing written: an id of a kind no work item has, `no Story S-0009 in the
  record` for one the record does not hold, `a work item cannot depend on
  S-0002: it is removed`, `S-0001 cannot depend on itself`, and a dependency
  that would close a cycle, `S-0001 cannot depend on S-0003: it would close a
  cycle`, whether S-0003 depends on S-0001 directly or through others. `none`
  given with an id is refused, `none stands alone: it takes every dependency
  away`. A Feature is amended by its title, its description, its criteria and its
  terms, so `--depends-on` given to one is refused as a part it has not.
- `fgraph show` lists `depends on` with each id and the bucket it is in now,
  `S-0001 (backlog)`, after the parent, and lists none for a work item that
  depends on none. The file holds the ids as `depends_on = ["S-0001"]`, only
  when there is one, read back in every state; an id of no kind, or the work
  item itself, makes the file refused when it is read.
- `fgraph status` marks what waits, the readings of S-0085 and S-0199: the line of a work
  item in Backlog that depends on one not completed starts with `~`, and
  `-- depends on S-0001` is on a line of its own below it, under its id, which opens with --, with each id not
  completed in the order written; the
  mark is gone once each is completed. A Feature in Backlog carries it when its
  first work item, the one its start takes, waits, with the ids that one waits
  for; a work item under a Feature is on no line of the Backlog. The mark is
  not the `!` of a block, which says `waiting on <who>` below its line: a block waits on a
  person, a dependency on a work item. A line longer than the terminal is cut
  as any other, and `fgraph watch` draws the same line.

## Filed during

A work item names the work item it was found during, the reading of S-0067:
`fgraph add --filed-during ID` of a Story, an Upkeep, a Bug, a Spike or a Risk, one id
of any kind of work item, a Risk included (S-0321), in any state but Removed. A Task and a
Feature take none.

- It is given at the add alone: when a work item was found does not change, so
  `fgraph amend` does not take `--filed-during`, and an amend keeps it.
- The ids are checked at the add, which is refused with exit 2, nothing written:
  an id of a kind no work item has, `no Story S-0009 in the record` for one the
  record does not hold, `a work item cannot be filed during S-0001: it is
  removed`.
- Which side is stored: the work item that was found keeps the id, as
  `filed_during = "S-0001"` in its file, only when there is one, read back in
  every state. The other side is derived: `fgraph show` of the work item found
  during lists `filed here` with the id of each work item that names it, in the
  order of the record, read from the record and stored nowhere.
- `fgraph show` of the work item that was found lists `filed during` with the
  id, after the work items it depends on, and lists none without one.

## Superseded by

A removed work item names the work item that supersedes it, the reading of
S-0068: `fgraph remove --superseded-by ID` of a Story, an Upkeep, a Bug or a
Spike in Backlog, one id of any kind of work item. It replaces the free text of
a reason such as `refiled under F-0002 as S-0050`. It belongs to the removed
state, with its removed time, not to every state.

- It stands in place of the reason or beside it: a remove with neither is
  refused naming both, `a remove takes --reason or --superseded-by, or both`.
  A reason is blank only when `--superseded-by` is given. A Feature is removed
  with `--reason` alone, and is refused `--superseded-by`.
- The ids are checked at the remove, which is refused with exit 2, nothing
  written: an id of a kind no work item has, `no Story S-0009 in the record`
  for one the record does not hold, `S-0001 cannot be superseded by itself`,
  `a work item cannot be superseded by S-0002: it is removed`.
- Which side is stored: the removed work item keeps the id, as
  `superseded_by = "S-0002"` in its file beside `removed` and `reason`, only
  when there is one. The other side is derived: `fgraph show` of the work item
  that supersedes lists `supersedes` with the id of each work item that names
  it, in the order of the record, read from the record and stored nowhere.
- `fgraph status` lists a removed work item with `superseded by S-0002` on a line of its
  own below it, under its id, before the reason given beside it, joined by a comma; `fgraph show` of it
  lists `superseded by` before `reason`.

## Amends

A work item names the completed work item whose landed behavior it changes, the
reading of S-0069: `fgraph add --amends ID` of a Story, an Upkeep, a Bug or a
Spike, one id of any kind of work item that is Completed. A Task and a Feature
take none.

- It is given at the add alone: which work item the new one changes does not
  change, so `fgraph amend` does not take `--amends`, and an amend keeps it.
- The ids are checked at the add, which is refused with exit 2, nothing written:
  an id of a kind no work item has, `no Story S-0009 in the record` for one the
  record does not hold, `a work item cannot amend S-0001: it is not completed`.
- Which side is stored: the work item that amends keeps the id, as
  `amends = "S-0001"` in its file, only when there is one, read back in every
  state. The other side is derived: `fgraph show` of the completed work item
  lists `amended by` with the id of each work item that names it, in the order
  of the record, read from the record and stored nowhere.
- `fgraph show` of the work item that amends lists `amends` with the id, after
  the work items it supersedes, and lists none without one.
- A no files the Bug, the decision of F-0011: `fgraph verify ID --no TEXT` of a
  completed Story, Bug or Upkeep keeps the answer no on it and adds, in the same
  write, a Bug in Backlog that amends it, as `fgraph add bug --amends ID` would:
  the next Bug id, its observed the text, its expected the Then of a Story or
  an Upkeep or the expected of a Bug. On an item completed with a commit it also
  holds its steps, the When of a Story or an Upkeep or the steps of a Bug, and its
  seen on, that commit: a `Reproduced`. An item completed with no commit alone files
  a Bug of the first form, a `Defect`, with neither. A Bug stated with a test
  (`--test`), completed with a commit, files a Bug with the same test, seen on
  that commit.
  Its title is `No at the verify of ID:` and the title of the work item. It joins the Feature of the work item while that
  Feature is not completed, by the rules of an add, else it stands alone.
- No move goes backwards: the work item stays Completed with its answer, and
  the Bug carries the work that remains. The Bug is saved first, then the work
  item; both are one commit, `fgraph: verify S-0001 no and add B-0001 in the
  record`, and a failure after the first save puts every file back as it was.

## Relations

The five typed relations of a work item, each a reference the work item that
names it stores, the other side derived from the record:

| Relation | Stored on | Derived side | Move that reads it |
|---|---|---|---|
| `parent` | the work item, as `parent`, the Feature it is under | the work items of a Feature | the start of the Feature, which starts its first work item |
| `depends on` | the work item, as `depends_on` | `depended on by` in the about of the other | the start of the work item, refused while one is not completed |
| `filed during` | the work item, as `filed_during` | `filed here` in the show of the other | none |
| `superseded by` | the removed work item, as `superseded_by` | `supersedes` in the show of the other | none |
| `amends` | the work item, as `amends` | `amended by` in the show of the other | none |

The criterion a work item realizes is kept on the work item beside its `parent`, as
`realizes`: it is not one of the typed relations read by `fgraph about` or the check of the
read, though `fgraph graph` holds it as the edge `realizes` to a criterion node, and a number past the criteria of the Feature is no refusal of a read.

Every relation is checked twice: at the write, by the command that makes it, and again at the
read, by every command, on the record as the worktrees compose it, so a work item that a
worktree of a started work item holds is no missing id. The read checks each relation the
record keeps: the `parent`, `depends on`, `filed during`, `superseded by` and `amends` of a
work item, the `is-a` and `part-of` between two terms, and the terms a work item, a Feature
or a knowledge line is about. Each must name a Feature, a work item or a term that the
record holds. A cycle is a chain of one relation that comes back to where it started, of
`depends on` between work items or of `is-a` or `part-of` between terms, or of
knowledge lines that supersede one another (S-0171), which no command closes and a hand edit or a merge can. A relation that
fails is refused with exit 2, nothing written and no traceback, in one line that names the
file that holds it:
`fgraph: error: <path>: <relation> names <id>, which is not in the record`, or
`fgraph: error: <path>: <relation> closes a cycle: S-0001 -> S-0002 -> S-0001`, or, for the supersedes,
`fgraph: error: <path>: supersedes closes a cycle: S-0001#1 -> S-0001#2 -> S-0001#1`, the file of the first ref.
A supersedes that names a ref no line of the record holds, as a hand edit or a merge can write it, is refused the same way, `fgraph: error: <path>: supersedes names S-0001#9, which no line of the record holds`, the file that holds it.
An `amends` must name a completed work item at the read as at the write (B-0028): an amends of a
work item in Backlog, started, blocked or removed, as a file edited by hand or merged can hold, is
refused the same way, `fgraph: error: <path>: amends names S-0001, which is not completed`; the
read takes the bucket of the work item from the record as the worktrees compose it, as the write does.

## About

`fgraph about ID` is a view of the links of an item: it reads the record as plain data
and writes nothing, and every other side of a relation is derived from the record, as
`fgraph show` derives it. A relation that holds nothing is not listed. Each heading carries
its count and each linked item is one line, its id, its bucket and its title.

- A work item lists, in this order: `feature`, `depends on`, `depended on by`,
  `filed during`, `filed here`, `supersedes`, `superseded by`, `amends`, `amended by`,
  `terms` and `knowledge`. A term is one line of its name and its meaning, a knowledge
  line one of its kind, its day and its text.
- A Feature lists `work items`, `terms` and `knowledge`.
- An id that `fgraph show` refuses is refused in the same words, exit 2.
- A term name is taken as `fgraph show` takes it, and the term lists its meaning and
  relations as `show` does, then the items and the knowledge lines about it and about
  every term above it. The walk follows both relations, `is-a` and `part-of`, from the
  term to the terms it names: the wholes it is part of and the kinds it is, and those
  above them, to any depth, nearest first. It ends on a term already reached, so a cycle
  ends it. A line or an item reached through another term is marked with that term, `(via
  gate)`; each is listed once, under the nearest term, so one about the named term
  itself is never marked. A term lists none of what is about a term under it. A word that is no id, no term of the record and no file is refused,
  exit 2, naming the three. This is what a term as a node answers and a tag could not: a
  tag is matched by its own name, a relation to the whole is not followed.
  A term also lists, under `files (N)`, the files it carries (S-0233): inferred, never
  written, from the completed work items directly about it -- not those about the terms
  under it -- as the files their commit and the commits of their Tasks changed in git
  (`term_files` of `src/flowgraph/about/carried.py`), each with the ids of those items.
  The link is coarse: every file of a work item about two terms is carried by both. Outside
  a git work tree the files are an empty list and about does not refuse.
  A term also lists, under `model (N)`, its model (Q-0019): the types of the modules named
  after it, each with its bases, its fields and, for an Enum, its members as `NAME = value`.
  It is derived from the code and nothing is stored. It reads Python types alone
  (`src/flowgraph/about/model.py`), a relation of two words showing as a field. The module
  is matched by the name rule of `fgraph shortfall`.
  A term that is part of another is also read from the modules of its part-of ancestors
  (S-0305): only the types named after it are listed, each line marked "(via WHOLE)".
  Left out: a field set in a method, a type defined only in the init module of a package,
  and a type whose name matches a term while its module is named after another. A module
  that is not valid Python is left out and named on the error stream.
  `fgraph about TERM --domains` reads the same name rule across the domains (S-0387, Q-0032#7,
  Q-0033#2): the files git does not ignore under the regions of about.regions, `src/` while it is
  not set, are read (S-0395), as the files of `src/` are, a number prefix of a folder or a file as
  `10_` is dropped before it is matched to a term, a region that is no folder directly under the
  repository root is refused at `fgraph config set`, a repository with no file in a region says so
  in one line, a domain is the package that holds a
  home, a folder named after the term is its own domain, and the definition a domain holds is the
  class named after the term with its fields in order. It lists the first 10 domains and folds the
  rest to a count, stores nothing, and a name that more than half the packages of the region hold
  as a file, with no class named after it, as `model`, is read as a role of a package and left
  out with one line that says so (S-0392). A home with no class named after the term lists the
  classes it defines, and a loose module of the top package is its own domain.
  The folder of text files named after the term is its own domain too (S-0396, Q-0033#2), the
  outermost one of a region, with a number prefix dropped, and a folder inside it is no second
  domain: its definition is thin, the headings of its `.tex` files, `\chapter`, `\section`,
  `\subsection`, then their `\label`, each in path order with a comment stripped and folded at 10,
  and it has no states. A folder with `.tex` and `.py` files is one domain that shows both reads.
  A folder of text files relates to another by a reference or an input (S-0391, Q-0033#2): a
  reference, `\ref`, `\eqref`, `\autoref`, `\cref` or `\Cref`, relates it to the domain folder that
  holds the `\label` of that name, an input, `\input` or `\include`, to the folder that holds the
  file it names, and only a folder that is a domain of a term of the vocabulary is related, one
  into its own domain never, a label nobody defines never. It is listed as `relates` with the
  labels referred and the files input, and as `related by` for a folder that refers to it, as the
  functions of Python are.
  A folder named after the term that holds no `.tex` and no `.py` file is no domain.
  After the blocks, two lines tell what the names hide, and never merge them (S-0388, Q-0033#2):
  one line when the class named after the term has different field names in its domains, and one
  line a match when its fields in a domain are those of a class of another name in another domain,
  read from every Python file of `src/`; a class of fewer than 2 fields shares no shape.
  A move of a domain is a public function that takes a type of the term and returns a kin type of
  it, the term in its next state; it changes nothing, and it is listed under `states` in the block
  of the domain with the types it takes and returns (S-0389, S-0393, Q-0033#2). What changes the
  state is the command of the move, an action named with an active verb (S-0394): a public
  function of any domain that calls the move, or reaches it through a private function or through
  another move, and returns no state, listed under the move as `run by` with its domain; a
  function that returns a state of any term, as a loader of a file or a move, is none and is
  passed through to what calls it, the first public function that returns no state is the command
  and what calls it is not followed, and a call whose value is thrown away of the move itself or of
  a function that returns a state, or only compared, is no call of the move, but a call that stands
  as a statement of a private function that returns no state, a helper that acts by its effects,
  leads up to its caller (B-0253). One that returns the type it
  takes is an update, listed apart, and a domain with none says it has no other state. A kin type
  is a class of the domain of one base with the term or joined with it in an alias union; methods
  are not read.
  An action that relates two terms is a public function whose signature names a type of each, a
  class of the family of the term or a class of its home whose name holds its word, listed under
  the block of the domain with the count of the names the domain imports of the other term's
  homes, and under the block of the other term as a domain that relates to it (S-0390,
  Q-0033#2); a name is resolved to its domain through the imports of its module, and one that
  cannot be is left out and counted in one line.
  A work item lists, under `types (N)`, the types its commits added, changed or removed
  (S-0329): the net of its Task commits per Python file under `src/`, the text before the
  first commit that touched it against the text after the last, so a type changed and changed
  back is not listed. Each is listed under its term, by the name rule above (a type two terms
  match is listed under both), then under `no term`. The commits are read from git in three
  commands however many, ordered by committer time with no ancestry read. A work item whose
  commits changed none prints `types  none changed`, one with no commit no line, its JSON key
  `types` being null; a Feature has none. A file that is not valid Python is skipped and named
  on the error stream, exit 0.
- A text that is no id and no term name, or a term name the record holds no term of,
  is read as the path of a file when it is a file from the directory fgraph runs in.
  A file a later commit deleted is answered the same (S-0080): a text is read as the
  path of a file too when a commit of the history of HEAD changed a file at exactly that
  path from the top of the work tree -- one `git log` run at the top, the path read
  literally, a file renamed since read under its old name (`touched_path` of
  `src/flowgraph/development/history_git.py`); it is then answered as a file on the
  disk, and a deleted file no commit of the record touched is said so in one line,
  exit 0. A path with a slash that no commit and no line knows is answered the same, as
  a file no commit touched, exit 0. A pattern, a directory, a dotted name with no slash,
  a file only a branch HEAD does not hold changed and a repository with no commit are not
  read as a file, so a mistyped id or term is refused as before.
  A file is a derived node of the record: nothing is stored for it. The answer is read
  from git, by the commit each completed work item and each completed Task names: the
  files that commit changed, as paths from the top of the work tree. A merge commit is
  read by what it brought to its first parent, so a landed work item names the files
  its branch changed. A commit git does not know names no file. The completed work
  items and Tasks whose commit changed the file are listed newest first, a Task under
  its work item; a file none touched is said so in one line, exit 0. Outside a git
  work tree a path is refused, saying the answer is read from git, and so is a path
  outside the work tree of the directory, exit 2. A text that is no id, no term and
  no file is refused, exit 2, unless a commit of the history of HEAD changed it or a line
  of knowledge governs it (below).
- What governs a file is read from the lines of knowledge. A text that is no id and
  no term is read as the path of a file too when a `--governs` line of the record
  names it, on the disk or not; outside a git work tree, or for a path outside the
  one of the directory, a path governed by a line lists those lines alone, and one
  governed by none is refused as above. `fgraph about` of a file lists, first,
  under `Governed by`, the lines that govern it, last noted first, each with its
  kind, its date, the id of its item and its text; then, as before, the completed
  work items and Tasks whose commits changed it. A governed file no commit touched
  lists the lines alone.
  After the items a file lists, under `terms (N)`, the terms it carries (S-0233): the terms
  of the completed work items whose commits touched it (`file_terms` of
  `src/flowgraph/about/carried.py`), each with the ids of those items, read from the items
  already found, with no git read of its own. It is coarse as the files of a term are:
  every file of a work item about two terms carries both.
  A line governs a path by `governs_path(governed, path)` of
  `across/knowledge_governed.py` (S-0213): true when the path is the governed path or
  lies under it by whole segments, one trailing slash ignored, so a line that governs
  `src/pkg` governs `src/pkg/module.py` and not `src/pkgx/other.py`. `fgraph about`,
  `fgraph about --through` and `fgraph brief` read it; the commit's judgement
  (`files_not_named`) reads the words of a Task and no `governs`.
- `--format json` prints the links as one JSON document (S-0156), a second formatter
  of the data the text words (`src/flowgraph/about/links.py`, worded by `about/text.py`,
  formatted by `about/document.py`). `text` is the default and prints what about printed
  before; a format that is neither is refused naming both, exit 2, before the record or
  git is read: `--format 'xml' is not text or json, the two formats of about`. The
  contract is that of the brief: keys sorted, an indent of two, a newline, null for
  nothing, `[]` for a relation that holds nothing -- every relation is present, where
  the text leaves out a heading with nothing. A work item holds `id`, `kind`, `title`,
  `feature`, `depends_on`, `depended_on_by`, `filed_during`, `filed_here`, `supersedes`,
  `superseded_by`, `amends`, `amended_by` (each a list of `id`, `bucket` and `title`,
  even where one item at most is linked), `terms` (`name` and `meaning`) and `knowledge`
  (`about`, `governs`, `kind`, `mark`, `noted`, `supersedes`, `text`). A Feature holds
  `id`, `kind` feature, `title`, `work_items`, `risks`, `terms` and `knowledge`. A term holds
  `name`, `kind` term, `meaning`, `added`, `is_a`, `part_of`, `kinds`, `parts`, `items`
  (`id` and `via`), `knowledge` (the keys of a line of `fgraph knowledge --format
  json`, and `via`), `via` null for what is about the term itself and the term above
  it otherwise, and `files` (`path` and `items`, a list of ids), `[]` for none. A file holds `path` as given, `kind` file, `governed_by` (the lines that
  govern it, as `fgraph knowledge --format json` lists one), `touched_by` (`id`,
  `commit` -- null when only a Task touched it -- `title` and `tasks` with `id`, `commit`
  and `title`) and `terms` (`name` and `items`, a list of ids), `[]` for none. `noted` and `added` are the full ISO time. A write and a refusal stay one
  line, never JSON (the decision of F-0018).
- `--through` (S-0176) lists in place of the links what is reached through several edges;
  of a work item, every work item it waits for through depends on, directly or through
  others, nearest first, each once, with its bucket, its title and `(via ID)`, the work
  item whose depends on names it. A completed work item is neither listed nor followed,
  since it holds nothing back; a removed one is listed and followed, as `fgraph start`
  names it. A Feature is refused, exit 2, in one line: `--through is answered
  for a work item, the ref of a knowledge line or a file: F-0001 is none of them`.
  `--format json` prints `id`, `kind`, `title` and `waits_for` (`bucket`, `id`, `title`, `via`). It
  is read by `waits_through` of `src/flowgraph/relation/model.py`, the shell
  `src/flowgraph/about/through.py` and the words of `src/flowgraph/about/waits.py`.
- `--through` of the ref of a knowledge line (S-0177), as `S-0001#1` in any spelling of
  its id, lists what a superseded line touched: the lines that supersede it under
  `superseded by`, the files it governs under `governs`, and under `started on them` each
  started or blocked work item whose Tasks name one of those files as a whole path, with
  `(names PATH)`. A live line is answered the same, with no `superseded by`; every Task of
  a started work item is read, completed ones too. A ref no line holds is refused, exit 2,
  in one line: `S-0001#9 is no knowledge line of the record: fgraph knowledge lists each
  line with its ref`. `--format json` prints `governs`, `item`, `kind` (`line`), `ref`,
  `started` (`bucket`, `id`, `names`, `title`), `superseded_by` (the ten keys of a line)
  and `text`. It is read by `line_touched` of `src/flowgraph/about/touched.py` with
  `named_paths` of `src/flowgraph/brief/model.py`, the rule of governing, and worded by
  the same module. `fgraph brief` tells the agent of a started work item (S-0172)
  when a line on its files was superseded since its start; this answers whoever asks of
  the line.
- `--through` of the path of a file (S-0178) lists the rules that hold for a file: under
  `Governed by` the live lines that govern it, those no later line supersedes, newest
  first, as the brief reads them, and under `Terms` every term those lines are about, then
  every term those are a kind of or part of, to any depth, nearest first, each with its
  meaning and its edge, spelled as `fgraph graph` spells its edges: `(S-0001#2 about gate)`
  or `(gate part of lane)`. The walk goes up, as `fgraph about` of a term goes. A
  file no live line governs is said so in one line, exit 0; a word that is none of an id,
  a ref, a term and a file is refused, exit 2, in the one line above. A file is read from the disk or from the lines that govern it, never
  from git. `--format json` prints `governed_by` (the ten keys of a line), `kind`
  (`file`), `path` and `terms` (`from`, `meaning`, `name`, `relation`). It is read by
  `terms_reached` of `src/flowgraph/across/term_reach.py`, worded by `src/flowgraph/about/rules.py`
  and asked through `src/flowgraph/about/through.py`. The reading of path-to-invariant
  resolution of the first pass is the one its Feature's open finding keeps.
- `--through` of a term (S-0266) lists, of a term, the live lines that are not open
  (B-0115#4) about it and about each term it is a kind of or part of, to any depth,
  newest first, each with the files it governs, the terms above it with their edges under
  `Terms`, and under `Work items` each work item in the Backlog, started or blocked that is
  about the term itself or whose Tasks name a file those lines govern, with `(about TERM)`
  or `(names PATH)`; one about an upper term alone is not listed. A term no live line is
  about is said so in one line, exit 0. `--format json` prints `governed_by`, `items`,
  `kind` (`term`), `name` and `terms`. It is read by `term_rules` of
  `src/flowgraph/about/term.py` and asked through `src/flowgraph/about/through.py`. It walks
  up, as several ids (`src/flowgraph/about/several.py`) and `fgraph about TERM` do: the
  three reads of the lines of a term go the same way (S-0273).
- The bound of the five questions (U-0041) is measured by `make bench`
  (`tests/bench/questions.py`, the target in `mk/python.mk`) on a synthetic record of
  1,500 files, a hundred runs each in one process: the medians of the run of 2026-12-01
  on the commit `58c2e468` were 1258.2 ms (`waits for`), 1828.2 ms (`touched`) and
  2261.9 ms (`rules`); `BENCH_MEDIAN_MAX_MS` is set to 3393, 1.5 times the slowest, by
  the rule of the developer. The run and the value are the notes of U-0041
  (`uv run fgraph show U-0041`). It is run by hand, not of `make check`.
- Every work item and Feature is tagged with the terms it is about. An add of one given
  no `--about` exits 0 and writes the line `fgraph: warning: ID is about no term: tag it
  with fgraph amend ID --about TERM` on stderr (S-0215); a Task and a term are never
  warned, as they take no `--about`. `fgraph shortfall` lists the items
  about no term by bucket (S-0230) and the project terms nothing is about (S-0244), which
  `fgraph remove` may then remove.

## Brief

`fgraph brief ID` prints the whole brief of a work item, the input a coordinator hands an agent
that develops it. It reads the record and git as plain data and writes nothing. It takes a work
item of any kind -- Story, Upkeep, Bug or Spike -- in any state, Backlog, InProgress, Completed
or Removed. The id of a Feature, the id of a Task and an id of no kind are refused, exit 2,
naming the four kinds; so is an id the record holds no work item of. It holds data alone: no
sentence on how the work is done.

The text is the text of `fgraph show ID`, then five sections, each left out when it has nothing,
so the brief of a work item that has none of them is exactly the text of `show`:

- `Worktree`: the branch `wi/ID-*` and the path of the worktree git holds for it, the first
  branch with a worktree, else the first branch alone; none for a record outside a git work tree
  or one git ignores.
- `Feature`: its id, its bucket, its title, its description and its knowledge lines.
- `Governed by`: (each line printed as `kind  day  ref  text`, then its mark; the decision of a Spike completed before S-0262 has no ref and prints its item) every live knowledge line of the record that governs a path one of the Tasks
  of the work item names, last noted first; a line a later line supersedes is left out (S-0162),
  by `live_entries`, the rule of `fgraph knowledge --live`, where `fgraph about` of a file lists
  every one.
- `Superseded since its start`: for a started or blocked work item, each line that governs a path
  one of its Tasks names and that a line noted after its start supersedes, one line each,
  `S-0001#1 superseded by S-0001#2 on 2026-01-03 UTC`, in the order of the lines that supersede
  them (S-0172), by `superseded_since` of `src/flowgraph/brief/model.py`; the start and the line
  are compared to the second, as both are kept, though the line prints the day; none for a work
  item in Backlog, completed or removed; `--format json` holds it as `superseded`, each
  `{new, noted, old}`.
- `Terms (n)`: each term the work item, its Feature or a line under `Governed by` is about, with
  its meaning, each once, in that order (S-0163).

A governed path is named by a Task by the rule the complete of a Task holds its commit to
(`files_not_named`, the decision of 2026-11-30 on U-0029, carried to B-0055): a word of the
title, the expected output or the description that is the path from the top of the repository,
once the brackets, quotes and punctuation around it and one leading dot-slash are dropped, a
line number or a test name after a colon cut, or a directory of two segments or more above the path written with a
trailing slash (src/flowgraph/ yes, src/ no). A path joined to other text with no space -- after an equals sign, inside
markup, before a comma -- is not named. `src/gate.py` is named in `changed: src/gate.py holds
the gate`, and is not named in `tests/src/gate.py` or in `src/gate.pyi`. A complete whose brief
names such a path is also refused at a sha that changes none of the files its brief names
(`check_sha_names_task` of `src/flowgraph/development/named_sha.py`, B-0135); a brief that names
no path is not judged. The refusal names the words it read as paths, sorted and joined by a
comma, as `T-0001 cannot complete: the commit SHA changes none of the files its brief names;
its brief reads as paths: wi/, src/a.py` (B-0183). The add of a guard Task of a Spike whose
brief holds such a word warns on stderr, exit 0, since a Spike is committed in the record alone
(B-0183).

`--format json` prints the same as one JSON document, a contract: the keys are sorted, the
indent is two, the text ends with a newline, a key that holds nothing is `null` and a list that
holds nothing is `[]`, so two runs on one record print the same bytes. The keys are `agent`,
`branch`, `bucket`, `complexity`, `criterion` (`answer`, `decision`, `expected`, `given`,
`cases`, `hypothesis`, `impact`, `invariants`, `observed`, `response`, `seen_on`, `steps`, `test`, `then`, `trigger`, `when`; `invariants` a list
of texts for a Story stated in invariants, S-0251, S-0278, `cases` a list of `input` and `output` for a Story
stated in cases, S-0252), `depends_on` (each with `id` and `bucket`),
`description`, `feature` (`id`, `title`, `bucket`, `description`, `knowledge`, or `null`),
`governed_by` (each with `item`, `kind`, `noted`, `text`, `about`, `governs`, `mark`, `ref`,
`supersedes`), `id`, `kind`, `knowledge` (each line with the same keys but `item`), `state`, `tasks` (each with `id`, `title`, `state`, `expected_output`, `check`,
`description`, `commit`, `reason`, `waiting_on`), `terms` (each with `name` and `meaning`),
`title`, `waits_for` -- the ids of `depends_on` whose bucket is not Completed -- and
`worktree`. `noted` is the full ISO time. A format that is neither `text` nor `json` is refused
naming both, exit 2.

With no Task started (B-0059), between two Tasks or once all are completed, `--not-named` lists
the files changed on the branch since it left main (`branch_files`, the merge base with main),
committed or not, that no Task of the work item names, over the texts of every Task. A file the
branch renamed is listed by both its paths (B-0213).

`fgraph brief ID --not-named` prints the files changed in the worktree of the work item and not
committed that the brief of its started Task does not name, one per line by path, or a JSON list
under `--format json` (S-0153). Changed is what the next commit of the Task can hold -- the
tracked files changed since HEAD, staged or not, a staged rename by both its paths (B-0062), a deleted file,
and the files git neither tracks nor ignores -- and not the commits on the branch already, each
held to the brief of its own Task at its complete. The files under the directory of the record
are never listed. The rule is `files_not_named` of `src/flowgraph/development/named_files.py`
over the title, the expected output and the description, the one `fgraph complete` holds the
commit of a Task to (S-0142), so a file listed is one the complete refuses once it is committed;
`Governed by` names a path by the same rule (`governing` of
`src/flowgraph/brief/model.py`, the decision of 2026-11-30 on U-0029, carried to B-0055), so a
line listed there governs a file the complete will take. The worktree is the one git holds for the work item, read from
main or from the worktree, else the work tree of the record. The read is `not_named_of` of
`src/flowgraph/brief/not_named.py`, the files listed by `uncommitted_files` of
`src/flowgraph/development/uncommitted_git.py`. With a worktree, the brief also reads the checkout
of main: `dirty_checkout` of `src/flowgraph/development/checkout_dirty.py`, the files
`uncommitted_beside_merge` lists in the work tree on main, those under the directory of the record left
out, named or not, said as the warning of the view, each on its line as `checkout of main: <path>`
(`dirty_checkout_of` and `dirty_checkout_document` of `src/flowgraph/brief/not_named.py`, B-0051).
It writes nothing and is not conditioned on
`development.enabled`. Refused, exit 2: a work item with no started Task and no worktree, with
`S-0002 has no started Task: --not-named reads the brief of the Task started`, read before git
is asked, only when it holds no worktree either, and a record outside a git work tree, with `S-0002 has no files changed to read: the
record is not inside a git work tree`.

`fgraph commit T-0001 --message TEXT` commits the work of the started Task (S-0161): every file
changed and not committed in the work tree of the record, the files `--not-named` reads, the files
under the directory of the record left out, and every changed file that its brief names committed, whatever another open Task names (B-0133), a changed file the brief does not name refused (B-0098), in one commit by `commit_files`, whose message is the
text given with the ids at its end, `fix: name the gate (S-0001, T-0001)`; ids of the Task already at its end, in either spelling, are stripped first and the warning line says so (B-0117). It commits a named file
removed with `git rm` and both paths of a named `git mv`, so the brief names both paths of a
rename (B-0062). It says `committed
T-0001 of S-0001 at <sha>`, the sha `fgraph complete T-0001 --commit` takes, and does not complete
the Task; it writes no file of the record and takes its lock; it is not conditioned on
`development.enabled`. It runs the check of the Task first, `check_task_run` of
`src/flowgraph/development/task_run.py` with the verb commit, as the complete does (B-0093); a
Task with no check runs none. The commit of the last open Task of a work item, every other Task of
it completed or removed, then runs the gate of `development.gate` in the worktree of the work item
(`check_commit_gate` of `src/flowgraph/development/commit_gate.py`, S-0303#2); none is run with
another Task open, no gate set, the development off or the work item blocked, and `fgraph land`
keeps its own run of the gate. The tool commit of `fgraph mcp` answers the gate's refusal as a tool error whose text holds the last 20 lines the gate printed, before its refusal line; the tool land answers a refused gate the same way, the tools commit and complete answer a failing check of the Task as they answer a gate, its last 20 lines before the refusal line (B-0251), and the command line prints the check and the gate as it runs. Refused, exit 2, nothing committed: the check of the Task exiting
with another status than 0, with `T-0001 cannot commit: its check "<command>" exited with status
<n>`; the gate exiting with another status than 0, with `T-0001 cannot commit:
it is the last open Task of S-0001 and its gate development.gate = "<command>" exited with
status <n> -- nothing is committed`; a changed file the brief does not
name, by `files_not_named`, the whole commit, with `T-0001 cannot commit: its brief does not name
other.txt -- nothing is committed; take each back or have the brief name it`; nothing changed,
with `T-0001 has nothing to commit: no file is changed in <top>`; a Task that is not started or
whose work item is blocked, with `T-0001 is not started: fgraph commit commits the work of the
Task started`; a blank message, with `message is empty`; a record outside a git work tree, with
`T-0001 has no files to commit: the record is not inside a git work tree`; and, run on main for
a Task whose work item has a worktree, in the words of the block of a Task, `S-0001 is started:
its Tasks are written in its worktree, <worktree>`. The command is `commit_task` of
`src/flowgraph/development/commit_task.py`. A commit made off main also reads the checkout of
main: the files it holds changed and not committed, those under the directory of the record left
out, are named by one warning line, `fgraph: warning: the checkout of main holds changes not
committed: <files> -- the commit of T-0001 leaves them where they are`, exit 0 and the commit
made; a path git ignores is never named. A landing that runs its gate on main holds its merge
there; the files of that merge are left out, and a file changed beside it or after it is named,
as is any file when the merge is in conflict (B-0248). The read is `dirty_checkout` of
`src/flowgraph/development/checkout_dirty.py`, the files `uncommitted_beside_merge` lists in the
work tree on main; it is asked only off main (B-0049).

`fgraph scope PATH` answers by its exit status whether the brief of the started Task names a path;
a hook asks it before a write. It is `path_scope` of `src/flowgraph/brief/path_scope.py`, a view:
it reads and writes nothing. The path is read from the directory it is run in when relative and
need not exist. The tree of the path is the worktree of the repository it is under; the work item
is the owner of the branch `wi/<id>-*` of that tree, wherever fgraph runs. The work tree of a bare
repository (its git dir with GIT_WORK_TREE, which git lists as no checkout) counts as a tree of it.
Said holds the status
`run` returns, 0 by default. The cases, in order:

- a record outside a git work tree is refused, exit 2: `<path> cannot be answered: the record is
  not inside a git work tree`;
- a path in no work tree of the repository is out: `it is in no work tree of the repository`;
- a path git ignores in its tree is in, whatever the brief;
- a tree on the branch of a work item: the Task is its started Task, and with none the path is
  out, `<item> has no started Task`;
- a tree no work item owns, when started work items have a branch of their own (the mode branch):
  out, `it is in the worktree of no started work item`; under the trunk the started Tasks of
  every work item are asked;
- the path from the top of its tree is in when `files_not_named` of
  `src/flowgraph/development/named_files.py` over the title, the expected output and the
  description of the Task leaves it out of its answer, so a path under a directory of two segments or more named with a
  trailing slash is in; else out, `<task> of <item> does not name it`, or `no started Task names
  it` without an owner.

An out is exit 1 and one line on the error output, `fgraph: <path as given> is out of the brief:
<why>`; an in is exit 0 and says nothing. A file of the record is answered as any other.

## Goal

`fgraph goal ID [ID ...] [--hours N]` prints one line, the `/goal` a developer pastes into Claude
Code to start the agent-driven development of one Feature or of several. It reads the record and
writes nothing; fgraph never sets the goal, it words it. The scope is the Features named, in the
order named, each named once: its work items in Backlog, in the order they start. The output is
text only, the line and its newline.

The line holds, in this order: the Features and their end state, each with its own
`fgraph show F-ID lists` the ids as `a`, `a and b` or `a, b and c` `completed`; the bound, `or stop after N hours`; the
coordinator, one whole work item handed to one subagent, at most `development.parallel` at once,
or as many as can start when `development.parallel` sets no limit; and the halt, the goal is met
as well when the session prints `[HALT] <id>: <the decision needed>` on a change to a criterion,
a Task or the scope of a work item, or a removal, that the developer has not agreed. It says
nothing of models, review, landing or findings: that protocol stays in the skill of the
coordinator.

From the record come the ids of the Feature and of its work items in Backlog and
`development.parallel`; from the option come the hours, 8 by default. Everything else is fixed
text.

It is refused, exit 2, naming why: for a record whose development is off, naming
`development.enabled`; for one whose driver is a developer, naming `development.driver`; each
message says how to set the key with `fgraph config set`. A Feature with no work item in
Backlog is refused saying it holds none. A Feature holding a work item in Backlog with no Task,
or with no complexity, is refused in the words of the start of the Feature (B-0031), since no
start would take it and no coordinator could meet the goal: `F-0001 cannot start: S-0002 has no
Task to start with`, or `F-0001 cannot start: S-0002 has no complexity to start with: set it
with fgraph amend S-0002 --complexity low, medium or high`. The first such work item in start
order is named, and a missing Task is named before a missing complexity. Hours that are not a
whole number of 1 or more are refused saying so.

The wording follows the page of the documentation of Claude Code on `/goal`
(code.claude.com/docs/en/goal): one measurable end state, a stated check, the constraints that
matter and a bound, in a condition of at most 4,000 characters; the line is under that.

## Terms

A term is a word of the project and what it means, the first node of its ontology.
It is a node of the record of its own, not a tag on a line of knowledge, and it has
no flow: it is in no bucket and no queue, and it has no state, no Tasks and no
criterion. Once added it stays until nothing names it: a term is removed by
`fgraph remove NAME --reason TEXT`, its file deleted and git keeping the history, and
refused for a term an item or a knowledge line is about, a term another term names and
a term of the process (S-0216).

- A term holds its name, its meaning and the time it was added. Its name is its id:
  lowercase words of letters and digits joined by `-`, as `gate` or `work-item`.
  A name that reads as the id of an item, as `S-0001` or `F-0001`, is refused, so
  an id names one thing, and so is a name that is no such words. A name that is a
  spelling of an id a command reads, as `f15` or `s3`, is refused at the add (S-0124):
  `'f15' reads as the id F-0015: a term name is no id`. A term of such a name a record
  holds already, added before, is read as before, and a command still reads the name
  as the id, never as the term.
- A meaning says something: a blank one is refused naming the part, as the
  blank part of an item is.
- A term is renamed by `fgraph amend OLD --name NEW`, as `fgraph amend widget --name gadget`: NEW
  keeps the meaning, the day and the relations of OLD, and in one commit every other term
  related to OLD, every work item and Feature about it in any state and every knowledge line
  about it name NEW, and OLD is no term (S-0242). It is refused, exit 2 and nothing written, on
  a `wi/` branch, for a term of the process old or new, for a NEW the record holds or that is no
  term name, and while a started or blocked item is about OLD or holds a line about it.
- One file per term, `terms/gate.toml` in the record, with `name`, `meaning` and
  `added`, and `side = "process"` for a term put on the process, written for the process alone
  (S-0308). It is written beside its path and read back whole before it replaces
  it, and a file that holds no term is refused when read, naming the file.
- `fgraph add term NAME --means TEXT` adds it as one write and one commit, `fgraph:
  add term gate in the record`, and says `added gate`. The name of a term the record
  holds already is refused. A name of the process is taken too, with one line on stderr:
  `fgraph: warning: gate is a term of the process: it cannot be removed or renamed, and it stays
  on the side of the process`; a term of the project is never warned. The meaning of a term of the
  process is reworded by fgraph amend TERM --means, as that of any term is, its name and its side
  fixed. `fgraph terms` lists the terms in two groups,
  `project (N)` then `process (N)`, each term two columns in by name with its
  meaning, a group that holds none left out, or says in one line that the record
  holds none; `fgraph terms --format json` lists them as one JSON list by name, each
  with name, means, is_a, part_of and side, [] for none; the side is `process` for
  the 22 names and for a term put there with `fgraph amend NAME --side process`, else
  `project`, and the key category for a term that has one; a term that has a category prints it
  in brackets after its meaning, and `fgraph terms --category WORD` lists the terms of that
  category alone (S-0344); `fgraph terms --format mermaid` draws them as a
  Mermaid flowchart (S-0296), and any format that is none of text, json and mermaid is refused,
  naming the three. `fgraph show NAME` prints the term with its meaning; a name
  that is no term of the record is refused.
- The terms of the process are the 22 names PROCESS of
  `src/flowgraph/term/process.py` holds, the ones the record of flowgraph words;
  `term_of` says the side of a name, the side its file holds for any other, the project when it
  holds none. `fgraph amend NAME --side process` puts a term on the process and `--side project`
  takes it back; it is refused, exit 2 and nothing written, for one of the 22 names, for a
  term on that side already, beside another part of the amend, on the id of an item, and on a
  `wi/` branch with `NAME is not put on a side here: the branch wi/S-0001-a-slug writes
  S-0001 alone`. A term put on the process is still amended, renamed and removed, and a
  rename keeps its side. The meaning of
  each stays in the record of the project; `fgraph init` adds none; `fgraph show`,
  `fgraph brief`, `fgraph about` and `fgraph graph` list a term as before (S-0193).
- A term takes a category, one of `workflow`, `activity`, `actor` and `relation` (S-0344),
  by `fgraph amend NAME --category WORD`, taken back by `--category none`; it is held once in
  `src/flowgraph/term/category.py` and kept in the file of the term as `category`, written when
  set, so no file of a record changes. A term of the process, on either side, takes none, and a
  term with one is not put on the process. A term with a category is left out of
  `term-no-module`, as `fgraph shortfall` and its `--since` read it.
- A term is written on `main` alone, the developer's decision of 2026-11-22. On
  the branch of a work item `fgraph add term` is refused, exit 2, naming the work
  item the branch owns, and writes nothing. The worktree of a started work item
  reads the terms of the record of `main`, as the Task ids are read across the
  worktrees: `fgraph terms` and `fgraph show` of a term there list what `main` holds
  now, a term added after the start included.
- Every refusal is exit 2, with nothing written.
- Two terms are related by one kind of a closed set of two, held once in
  `src/flowgraph/term/model.py`: `is-a`, the first is a kind of the second, and `part-of`,
  the first is a part of the second. A relation is stored on the file of the first
  term alone, as `is_a` or `part_of`, a list of the names of the terms it names, so
  a relation is one write of one file; the other side is read from the record, as
  the work items that name one as their parent are. `fgraph relate TERM KIND TERM`
  keeps it as one write and one commit, `fgraph: relate gate in the record`, and says
  `related gate part-of lane`.
- `fgraph show` of a term lists `is a` and `part of` with the terms it names, and
  `kinds` and `parts` with the terms that name it by `is-a` and by `part-of`.
- A kind outside the set, naming the two, a term the record holds none of, a term
  related to itself, a relation kept already and a relation that would close a
  cycle of its kind are refused, exit 2, with nothing written. A cycle is
  found as for the work items that depend on one another: the second term reaches
  the first through relations of the same kind.
- `fgraph relate` is a write of a term, so it is on `main` alone as `fgraph add
  term` is, and refused on the branch of a work item the same way, with its own
  word: `gate is not related here: the branch wi/S-0001-a-slug writes S-0001 alone`,
  the refusal of `add term` being `... is not added here: ...`. A term the record
  holds is refused as related, a new one as added.
- A relation is taken back by `fgraph relate TERM KIND TERM --remove`, one write of the file of
  the first term and one commit, `fgraph: unrelate gate in the record`, saying `unrelated gate
  part-of lane`; both terms stand. A relation the first term does not hold is refused, exit 2,
  `gate is not part-of lane`, with nothing written; it is refused on a `wi/` branch as relate is.
- A developer declares a relation of their own as a term of the category relation, with its
  meaning, and relates two terms by it with the same command, `fgraph relate order paid-by
  customer` (S-0345). It is stored on the file of the first term alone, under the table
  `relations`, the name of the relation over the names of the terms it relates the first to,
  written only when it holds one, so no file of a record with none changes; it is held in
  `src/flowgraph/term/declared.py`. Either end may be any term, of the project or of the process;
  the relation may close a cycle and may relate a term to itself, and it is never walked by
  `fgraph about --through`. It is read from each of the three terms, `relation  order paid-by
  customer` in `fgraph about` and `fgraph show` and the key relations in their JSON; `fgraph terms`
  holds it on the term it starts from in its three formats, and `fgraph graph` as an edge of the
  kind `relation`, its name under the key `relation` (`src/flowgraph/graph/declared.py`). A rename
  of any of the three terms carries it; the removal of any of them, and the category relation
  taken from its term, are refused while it stands, naming it.
- A workflow is read as its activities in order (S-0346), in `src/flowgraph/term/workflow.py`, a
  pure read of the terms that stores nothing: its activities are the terms of the category
  activity part of it, their order the declared relation `followed-by` between two of them, each
  after those that lead to it, and who does one each term it is `done-by`; the two names are fixed
  there, and no other relation is read as either. Where the steps leave a choice, and where a loop
  leaves none free, the activity whose term was added first goes first, then by name, so a rename
  keeps the place. `fgraph about` of a workflow lists them under `activities (N)` and its JSON
  under the key activities, and `fgraph terms WORKFLOW --format mermaid` draws a workflow named
  alone with them and their actors.
- A work item, a Feature and a line of knowledge name the terms they are about,
  each by its name. The item or the line stores them, as `about`, a list of names
  in the order given, each once, in its file: at the top of the file of the item
  and in the `[[knowledge]]` table of the line. A term stores nothing of it; the
  items and lines about a term are read from the record, as the other side of a
  relation is. `--about TERM`, once per term, is taken by `fgraph add` of a work
  item or a Feature, by `fgraph amend` of one in Backlog, which gives the terms
  in place of its own and, as `--about none`, takes them all away, and by `fgraph
  note`. A term the record holds none of is refused, exit 2, naming `fgraph add
  term`, and so is `none` given with a term; nothing is written. A term is checked
  against the terms of the record of `main`, so a term added there after a branch
  was cut is accepted on the branch.
- A line of knowledge names the files it governs, with `--governs PATH`, once
  per file, taken by `fgraph note`. The line stores them, as `governs`, a list of
  paths in the order given, each once, in its `[[knowledge]]` table. A path is kept
  as written: from the top of the git work tree of the directory fgraph runs in, or
  as given outside one, and it is never checked against the disk when it is
  written, so a governed file may be renamed or not yet written; the read of
  `fgraph shortfall` lists a live standing line whose governed path is gone
  (S-0246). A file stores nothing of it; the lines
  that govern a file are read from the record, as the other side of a relation is.
- `fgraph show` of an item lists `about` with its terms, and each of its lines
  ends with its mark when it has one, then `(about gate, lane)` when it has
  terms, then `(governs src/gate.py)` when it governs files. `fgraph show` of a term lists,
  after its relations, `items` with the ids of the work items and Features about
  it and `knowledge` with the lines about it, the last noted first, each with the
  id of its item; both are read from the record, the started work items where
  `fgraph status` reads them. `fgraph knowledge --about TERM` narrows its list to
  the lines about that term; a term the record holds none of is refused.

## Graph

`fgraph graph` is a view of the whole record as a graph: it reads the record as plain
data, as `fgraph about` and `fgraph knowledge` do, and writes nothing. Its one format
is `json`, the default; another word is refused naming it, exit 2. The document holds
three lists.

- `nodes`: each has `id`, `kind`, `title` and `bucket`. The kinds are `feature`,
  `criterion`, `story`, `upkeep`, `bug`, `spike`, `task`, `term`, `line` and `file`. The title of a term is its
  meaning. The bucket is that of a Feature or a work item as `fgraph status` lists it,
  and `null` for a term, which is in none. A Task node has a fifth key, `state`, after
  `bucket`: `backlog`, `started`, `blocked` or `completed`, the words of a Task in
  `fgraph status --format json`. Its `bucket` is the one `fgraph show` lists the Task in:
  backlog, in-progress for a started and a blocked one -- `state` tells them apart --
  completed, and removed for every Task of a removed work item, whose `state` is the one
  it kept. The node of a work item and of a Feature has the four keys alone; a term node and a line node hold a side,
  project or process, after their bucket, `null` for a line placed on no side (S-0310). A term
  node that has a category holds the key `category` after its side: `workflow`, `activity`,
  `actor` or `relation`, as `fgraph terms` writes it. A term with none, and every other node,
  holds no such key.
  Every line with a ref is a node of kind line, its `id` the ref of `fgraph knowledge` and
  its title the text; its `bucket` is `null` when live and `superseded` when a later line
  supersedes it. Each file a live line governs is a node of kind file, its `id` and title
  the path as the line keeps it, once however many lines govern it, its `bucket` `null`;
  a superseded line governs none. The criterion a work item realizes is a node of kind
  criterion, its `id` the Feature, a colon and the place (`F-0001:1`), its title the text,
  its `bucket` `null`, only where a work item realizes it (S-0214, S-0265). A `realizes`
  edge is written only to such a node, so a work item whose criterion its Feature no longer
  holds has none (B-0228).
- `edges`: each has `kind`, `from` and `to`. The kinds are `under` (a work item to its
  Feature), `realizes` (a work item to its criterion), `task of` (a Task to its work item),
  `depends on`, `filed during`, `superseded by`, `supersedes` and `amends` (a work item or
  a line to another), `is a` and `part of` (a term to another) and `about` (a work item, a
  Feature or a line to a term). An edge is written once, on the side that names it, never
  as its other side. After `about` come `noted on` (a line to its work item or Feature) and
  the edge kinds governs and names: `governs` goes from a live line to each file it governs, `names` from a
  Task to a governed file it names, read by the rule of `fgraph brief` (a whole path in the
  title, the expected output or the description of the Task). So one read goes from a
  rule to its file, to the Tasks and, by `task of`, to their work items, and by `noted on`
  and `about` from a line to its item and its terms; the terms the rules of a file reach
  are read with `fgraph about FILE --through`. An edge whose two ends differ in side
  crosses from one side to the other, so a line of the process about a term of the project
  is one such edge.
- `knowledge`: the lines of every work item and Feature, each with its `item`, `kind`,
  `noted`, `text`, `about`, `governs`, `ref` and `side`, the ref of the line as `fgraph knowledge`
  lists it, `null` for the decision of a Spike completed before S-0262, and the side of the
  line, `null` for none: the join of the list to the nodes.

The order is fixed: the nodes by id, the edges by their kind in the order above and
then by their two ends, the knowledge lines by item and time noted, and the keys of
each object in the order given here, so two runs on one record print the same bytes.

`fgraph graph --side project` or `--side process` prints the graph of one side alone (S-0343);
any other word is refused naming the two, exit 2. A term and a knowledge line are of the side
they hold, a line with none of the process; every other node, a file too, is of the process.
The cut is made last, after the relations of the whole record are read: it keeps the nodes of
the side, each edge that touches one of them and the far end of that edge, and
a node outside the side holds `outside` true, a node of the side no such key. An edge with both
ends outside the side is dropped, and so is a node reached only through an outside node. The
knowledge list holds the lines of the side, and the document names its side last, under `side`.
With no side the output is what it was.

## Show as JSON

`fgraph show ID --format json` prints the item as one JSON document, a second formatter
of the data the text words, with no fact read back from the text (S-0154). A ref of a
knowledge line (`fgraph show S-0001#1 --format json`) prints that line alone: the keys of a
line of `fgraph knowledge --format json` with `superseded_by`, the refs that supersede it.
`text` is the
default and prints what show printed before; a format that is neither is refused naming
both, exit 2, before the item is read, and an id of board 1 is answered by its archive
first:

```text
fgraph: error: --format 'xml' is not text or json, the two formats of show
```

The contract is that of the brief: keys sorted, an indent of two, a newline, `null` for a
key that holds nothing and `[]` for an empty list, so two runs print the same bytes. The
documents are written by `work_item_json` and `feature_json` of
`src/flowgraph/status/show_document.py` and by `term_json` of
`src/flowgraph/across/term_document.py`. `noted`, `on` and `added` are the full ISO time. A write
and a refusal stay one line, never JSON (the decision of F-0018).

- Work item (28 keys): `about`, `agent`, `amended_by`, `amends`, `bucket`, `commit`,
  `complexity`, `criterion`, `depends_on`, `description`, `external_name` (the name of its
  counterpart in the tracker, `null` before it has one; `fgraph add` takes it by `--external-name`, S-0287), `filed_during`, `filed_here`,
  `id`, `kind`, `knowledge`, `parent`, `progress`, `realized`, `realizes`, `reason`,
  `state`, `superseded_by`, `supersedes`, `tasks`, `title`, `verified`, `waiting_on`.
  The `criterion` holds fourteen parts, `answer`, `decision`, `expected`, `given`,
  `hypothesis`, `impact`, `observed`, `response`, `seen_on`, `steps`, `test`, `then`, `trigger` and `when`, each `null` when its kind does not state
  it, and `invariants`, the list of the invariants of a Story stated in invariants, `null` for every other
  form (S-0251, S-0278), and `cases`, the list of the cases of a Story stated in cases, each an `input`
  and an `output`, `null` for every other form (S-0252). `depends_on` holds objects of `bucket` and `id`. Each Task holds `bucket`, `check`,
  `commit`, `description`, `expected_output`, `id`, `progress` (its own lines, each
  `noted` and `text`), `reason`, `state`, `title` and `waiting_on`. Each knowledge line
  holds `about`, `governs`, `kind`, `mark`, `noted`, `superseded_by` (the refs that
  supersede it), `supersedes` and `text`. `verified` holds `answer`, `on` and `text`, or
  is `null`. `progress` holds the lines of the work item itself, each `noted` and `text`.
- Feature (14 keys): `about`, `bucket`, `commit`, `criteria`, `description`,
  `external_name` (as a work item's), `id`,
  `kind`, `knowledge`, `reason`, `risks`, `title`, `waiting_on`, `work_items`. `criteria` holds
  `met`, `number`, `realized_by` and `text`; `work_items` holds `bucket`, `id` and
  `title`; its knowledge lines are those of a work item. It holds `risks` (S-0322), the Risks
  under it that are neither completed nor removed, each `bucket`, `id` and `title` as
  `work_items`, an empty list for none.
- Term (10 keys): `added`, `is_a`, `items`, `kind`, `kinds`, `knowledge`, `meaning`,
  `name`, `part_of`, `parts`. Each knowledge line holds `about`, `governs`, `item`,
  `kind`, `mark`, `noted`, `ref`, `supersedes` and `text`, as `fgraph knowledge --format
  json` lists one.

## Status as JSON

`fgraph status --format json` is a second formatter of the rows `fgraph status` lists, the
reading of S-0087: no fact is computed again and none is read back from the text. It is
read by a consumer that parses it, so the keys below are a contract. `text` is the default
and prints what status printed before; another word is refused naming both, exit 2, as
`fgraph graph` refuses one. `--all` changes nothing for JSON, which lists every item
anyway, and neither does `--backlog`; `fgraph watch` stays text. The keys of every object are sorted, the indent is two
and the text ends with a newline, so two runs on one record at one time of the clock print the
same bytes.

`fgraph status --format json --short` prints the document under two cuts and no other change
(S-0170, the decision of 2026-11-30): each bucket lists its first items, as many as the tops of
the configuration say (`--all` and `--backlog` widen them as they widen the text), and its `count`
stays that of every item; a work item holds no key `tasks`, in a bucket and under a Feature alike,
and keeps its `progress`. `can_start`, `next_to_start` and `ready_for_review` stay whole, so an id
the top leaves out is still named by `can_start` and `ready_for_review`. The keys and the bytes of
the document without `--short` do not change; `--short` changes nothing for text. A key
that holds nothing is `null`, never an empty text; a list that holds nothing is `[]`.

- Document: `buckets`, one object per bucket, always the four, in the order of the flow
  (backlog, in-progress, completed, removed; removed too when empty), the names a client
  that reads them adopts; `can_start`, the ids
  of every work item that can start now, in the order they take their places, the work
  items of a started Feature first (S-0110, which adds it to the reading of S-0087), `[]`
  for none; `next_to_start`, the first of them, or `null`; `ready_for_review`, the ids of
  every work item the text marks `@`, in the order it lists them, a work item under a
  started Feature in its place (S-0114), `[]` for none; `risks`, the open Risks, each shaped as
  a work item of a bucket, in the order they were filed, whole under `--short` too but with no
  `tasks`, `[]` for none (S-0318). A Risk is in none of the four buckets while it is open, and
  `can_start`, `next_to_start` and `ready_for_review` never name it; one removed is an item of
  the bucket `removed`, its `kind` `risk`. `outside` is `null` with no snapshot of the last
  `fgraph tracker pull`, else an object: `seen_at`, the time of that read; `count`, the outside
  items in progress it read; `items`, each an object `name`, `type`, `state`, `title` and
  `changed_by`, as the tracker gave them, every one in the full document and the first as many as
  `status.outside` says under `--short` (S-0363).
- Bucket: `name`; `count`, the number of its items; `items`, every one of them, in the
  order the text lists them.
- Work item (an item of kind `story`, `upkeep`, `bug`, `spike` or `risk`): `id`; `kind`; `title`;
  `state`, as the record writes it (`backlog`, `started`, `blocked`, `completed`,
  `removed`); `commit`, the one it was completed in; `answer`, the one a
  completed Risk was closed with (`resolved`, `mitigated`, `accepted` or `occurred`), `null` for
  every other item (S-0319); `reason`, the one it was removed
  for; `superseded_by`, the id that supersedes it; `progress`, an object `completed` and
  `total`, its Tasks completed of all, a removed Task counted in neither (S-0147);
  `tasks`, in the order written, a removed one among them; `waits_for`, the
  ids it depends on that are not completed, in the order written.
- A work item holds its `block` too, the reading of S-0138: an object `reason` and
  `waiting_on` while it is blocked, else `null`, in a bucket and under a Feature alike, as
  the `block` of a Feature is built; its `state` is then `blocked`, and its `reason` stays
  the one it was removed for.
- A work item holds its `complexity` too, the reading of S-0112: `low`, `medium` or
  `high`, else `null`; a Task and a Feature hold none.
- A work item of the full document (not of the `--short` one, which the tool `status` of
  `fgraph mcp` prints) holds `flow` too (S-0192): `null` before its start and once removed,
  else `lead_seconds` (whole seconds from the time it was created to its end), `cycle_seconds`
  (from its start to its end) and `held_share` (the share of its lead time it was held in the
  Backlog before its start, 0 to 1 in two places). The end of a completed work item is the time
  it was completed, that of one in progress the clock, so the times of an item in progress run
  to the clock. `FlowTimes` and `flow_times` of `src/flowgraph/work_item/flow.py` compute
  them, `timed` of `src/flowgraph/status/timed.py` sets them on the rows, `run()` of
  `src/flowgraph/cli.py` reads the store through it for the full document and for `--times`,
  and the row of a completed work item keeps its started time for it. The record keeps of a
  block only the `since` of the one open now, so the held share is the wait before the start
  and never the time blocked. A Feature holds none of its own.
- `fgraph flow` (S-0219) prints the flow of the whole record: the work items completed per week
  of the last 4 weeks (`--weeks N`), this week first, a week being 7 x 24 hours ending at the
  clock, and the median and the longest cycle time of the last 10 completed work items
  (`--last N`) with the id of the longest; `--format json` holds the sorted keys `throughput`
  and `cycle`. Beside the work items it counts, in the same windows, the terms added per week
  (`terms`) and the knowledge lines noted and superseded per week (`knowledge`), each read from
  the record at its own time. Features, Tasks and removed items are not counted; a count below 1
  or another format is refused with exit 2. `flow_output` of `src/flowgraph/status/flow_report.py`
  reads the rows through `timed` at the clock it is given and writes nothing; `flow` is one of
  `READS`, so
  it takes no lock, and no tool of `fgraph mcp` lists it.
- Task: `id`; `title`; `state` (`backlog`, `started`, `blocked`, `completed`, `removed`);
  `commit`; `reason` and `waiting_on`, those of a block, `null` unless it is blocked; a
  removed Task holds the `reason` it was removed for and `waiting_on` `null` (S-0147).
- Feature (kind `feature`): `id`; `kind`; `title`; `commit`; `reason`, the one it was
  removed for; `progress`, an object `completed` and `total`, its work items completed of
  those it holds; `waits_for`, what its first work item in Backlog waits for; `block`, an
  object `reason` and `waiting_on` while it is blocked, else `null`; `work_items`, every
  work item under it as a work item above, in any state -- Backlog, started, blocked,
  completed or removed -- in the order `fgraph show` of the Feature lists them (the reading
  of T-0370: the hook that parses the document cannot ask again). The text lists the
  started ones and, under a Feature in progress, the completed ones; the document lists all
  of them, and `progress` counts them as before. The JSON does not change with the text (S-0133).

A work item holds its `agent` on every item of a bucket and in the `work_items` of a
Feature, the reading of S-0113: the name it is handed to, else `null`.

The block of a Task is its own state and is carried by the Task: a Feature does not copy
it, as the text line of a Feature does. The node of a Task in `fgraph graph` carries the
same `state`, with its bucket (see Graph).

## Tools over stdio

The hypothesis of Q-0002: can one stdio server of the Model Context Protocol, written on the
standard library and pydantic alone, list the commands of fgraph as tools and make both the
writes of main and those of the worktree of a work item? Its evidence is in four parts, Wire,
Where a call is written, The mcp package and Answer; each is measured on a probe that is a
throwaway of `local/scratch/q2/`, never committed.

`fgraph mcp` serves the commands of fgraph as tools of the Model Context Protocol to an agent
session over stdio, with no shell (S-0157, on the decision of Q-0002). It reads one JSON-RPC 2.0
message a line on stdin and writes one reply a line on stdout and nothing else there. `initialize`
answers the version asked when it is one of 2025-11-25, 2025-06-18, 2025-03-26 and 2024-11-05,
else 2025-11-25, the capability `tools` and `serverInfo` fgraph; `ping`, `tools/list` and
`tools/call` are answered; a notification is given no reply; any other method is answered -32601,
so a client that asks first a newer method, as Claude Code asks `server/discover`, falls back. A
line that is no JSON is -32700 and one that is no message -32600, with the id null; a tool it does
not hold is -32602 and a run that raised -32603; arguments a tool does not take are a tool error
naming the first one. Here each call is a run of fgraph in the directory it names, `run()` of
`src/flowgraph/cli.py` in process on the effects `main()` gives it, so one server writes main and
the worktree of a work item; the result is what the command printed, a refusal its one line as a
tool error (`isError`). Each call of a tool reads the version of fgraph installed then; when it
differs from the `serverInfo` version of the running server, the answer, a result, a tool error
or the message of a -32603, ends with a text naming both versions and asking to reconnect the
session (B-0118), whatever the record holds. `mcp` writes nothing itself and is of `READS`, so the server holds no lock
while it serves and each write takes its own as the command line does; it needs no record; it
exits 0 when stdin closes, or once the first reply that is refused shows the reader of its output
has closed: the calls it has read by then still run, and the exit comes at the next line read or at
the end of stdin. The calls of the tools that write
run on a thread for each directory they name, by its real path: the calls of one directory run one
after the other, in the order read, and those of two directories side by side, so a write on main is
not held by the gate of a commit in a worktree. A read is answered while a write runs once that write is 2 seconds
old, before the reply of the write, and one behind a quicker write waits for it, so a move and the
read sent with it stay in order (B-0224). The tool of S-0157 is `status`, its one argument `directory`, returning
what `fgraph status --format json --short` prints there since S-0170, the short document of Status
as JSON, so the result of a big record is given in itself. The modules are `src/flowgraph/mcp/tools.py` (a
tool as data), `reads.py` (the reads), `protocol.py` (the reply to a line) and
`src/flowgraph/mcp/stdio.py` (the shell).

Its reads are the five reads of fgraph mcp (S-0158): status (directory), brief
(directory, id), show (directory, id: a work item, a Feature or a term), knowledge (directory) and
about (directory, id: a work item, a Feature, a term or a file), each the command of its name with
`--format json`, so a call is given the same bytes as the command prints there, the documents of
Brief, Show as JSON, Status as JSON and of fgraph knowledge and fgraph about named in those
sections. They write nothing and take no lock; knowledge takes the filters of fgraph knowledge, each
optional, among them unplaced, a boolean false by default that lists the lines placed on no side
alone; an agent reads the lines it needs from the document. An id the record does not hold, as S-0009, is given back as a
tool error holding the one line fgraph prints, `fgraph: error: no Story S-0009 in the record`. The
tools are `READ_TOOLS` of `src/flowgraph/mcp/reads.py`.

S-0159 adds the moves of fgraph mcp: `start` (`directory`, `id` optional, and `agent` when a work item is
handed), `hand` (`directory`, `id`, `agent`), `block` (`directory`, `id`, `reason`,
`waiting_on`), `unblock` (`directory`, `id`), `note` (`directory`, `id`, `kind` -- finding,
decision, deviation or progress -- and `text`), commit (directory, id, message) and `complete`
(`directory`, `id`, `commit`), each the command of its name, a text given as `--option=value` so the
text after a flag is kept, and a positional word that begins with a dash is refused, as "refused:
X is no title of an item: a title does not begin with a dash" (B-0250). `commit` runs `fgraph commit` in the directory the call names, the
worktree of the work item, and answers with its line, `committed T-0001 of S-0001 at <sha>`, the sha
the tool `complete` takes, so a Task is committed and completed with no shell (S-0164);
`src/flowgraph/mcp/moves.py` holds it.
Also, the tool note takes the options of fgraph note (B-0048): mark -- standing or open, passed
as --mark=standing or --mark=open -- side -- project or process, passed as --side=project or
--side=process -- and about, governs and supersedes, lists passed once per
value as --about=TERM, --governs=PATH and --supersedes=REF after the text; a progress line given
one is refused by fgraph in its own line.
Also, the tool place sets the side of a knowledge line (S-0381): its arguments are ref, the ref of the line as S-0001#2, a positional word refused when it begins with a dash, as "refused: X is no ref of a line: a ref does not begin with a dash", and side, project or process, a Literal of the arguments, so a third word is refused by them; it runs `fgraph place --side=SIDE REF` in the directory the call names and answers what the command prints, a line that holds its side being a tool error; it is served beside note in MOVE_TOOLS as a write.
The id of the tool start is optional:
with no id the tool start takes the first line of the Backlog that can start, as `fgraph start --agent NAME` does (S-0113, S-0121), and answers with the line that names it, so an agent claims its work with no shell (S-0165); `next_to_start` of the status tool is the line it would take.
Each is written where that command run in the directory of the call writes it (Who writes what):
the start of a work item on main, the moves of its Tasks, its notes and its hand in its worktree,
one server serving both. A refusal is a tool error holding its one line, nothing written, as
`fgraph: error: T-0002 cannot complete: its check "exit 3" exited with status 3`. Before it
serves, the server keeps fd 0 and fd 1 for the protocol and points them at /dev/null and at
stderr, so a step run by `run_gate` writes on its stderr and reads nothing. The check of a Task
and the gate of a landing are run by `run_gate_tail`, which keeps the last 20 lines of a failing
one for the answer: neither writes on the stderr, a failing one is answered in the text of the
tool, a passing one prints nothing (S-0314, B-0251). The tools are `MOVE_TOOLS` of `src/flowgraph/mcp/moves.py` and the streams
`protocol_streams` of `src/flowgraph/mcp/stdio.py`.

S-0160 adds the closing of a work item as two tools, `land` (`directory`, `id`, `message`, and
the `decision` and `answer` -- yes or no -- of a Spike) and `verify` (`directory`, `id`, `answer`
-- yes or no -- and `text`), the commands `fgraph land` and `fgraph verify` run on main, so the
work item is completed at the commit of its landing and its answer kept as those commands leave
them; they are called on main. The rule is that no tool of fgraph mcp takes the approval of a
landing: under `development.approver = developer` the tool
`land` is a tool error holding `fgraph: error: S-0001 cannot land: development.approver =
developer, the landing waits for the developer -- run fgraph land S-0001 --approved once the
developer approves it`, and the developer lands it on the command line. The tool `complete` refuses the answer `accepted` of a Risk
(S-0323): fgraph cannot tell who runs a command and the answer is the developer's alone, so the call
is a tool error that names the command the developer types, as the tool `land` is given no approval;
it reads the id of the call, so a Spike keeps the word, and the command line stays open to whoever
has a shell. The tools are `CLOSING_TOOLS` of
`src/flowgraph/mcp/closing.py`.

S-0185 adds the planning moves: `add_feature`, `add_story`, `add_upkeep`, `add_bug`, `add_spike`,
`add_task` and `add_term`, then `amend`, `remove` and `reorder`; each takes `directory` and the
arguments of its command, an option given several times as a list. The tool add_task takes guard, true for a Task whose check is meant to pass on its first run, as fgraph add task --guard does (S-0206). Add is seven tools, since the
input schema of a tool is one object and each kind takes its own arguments, so the tool per command
of Answer is a tool per kind here. Every option is given as `--option=value` and the title or the
name after `--`; the text after an option is kept, and a title or a name that begins with a dash
is refused: "refused: X is no title of an item: a title does not begin with a dash" (B-0250). Each is written where its command run
in the directory of the call writes it (Who writes what). No tool confirms a plan: the developer
agrees a plan before the first add, outside fgraph. The tools are `ADD_TOOLS` of
`src/flowgraph/mcp/adds.py` and `PLANNING_TOOLS` of `src/flowgraph/mcp/planning.py`.

S-0323 adds `add_risk` (`directory`, `title`, `trigger`, `impact`, `response`, `parent`,
`complexity`, `depends_on`, `filed_during`, `about`, `description`) beside the other adds, and the
tools `complete` and `land` take a Risk as their commands do. To keep the array of tools/list
within its ceiling the tools of the moves list no description of their `id`, which the
instructions of the server say once. B-0204 gives the tool `amend` the `trigger`, `impact` and
`response` of a Risk, as `add_risk` takes them; the descriptions of `backlog` of `status` and of
`not_named` of `brief` go for the room.

S-0186 adds four tools on the record as a whole: `release` (directory, version), `goal` (directory,
id, hours), `config_show` (directory) and `config_set` (directory, key, value). `goal` and
`config_show` give the text their commands print, which have no JSON. The two actions of
`fgraph config` are two tools, the name of a tool being one word, and `fgraph config unset` is served
as config_unset from S-0380. A release is refused as on the command line -- nothing completed since the last tag, a work
item with no answer of `fgraph verify` (a Story whose When opens with the command that tags aside), a version tagged already or below the last tag -- its one line a tool error. No
tool takes an approval: under `delivery.approver = developer` a release that tags is refused with
the line that names `--approved` on the command line. config_set refuses development.approver, development.gate and delivery.push, delivery.bump, delivery.install, development.lint, tracker.token-file, tracker.resolution-text, delivery.main and delivery.approver, tracker.name, tracker.organization, tracker.project, tracker.area, tracker.team and tracker.iteration, development.enabled, development.merge, delivery.tag, delivery.install_at, development.mode and git.commit, the
same way, the keys of `HeldKey` of `src/flowgraph/mcp/record.py`, a key added to that enum being one more
member, and its one line is a tool error. The tools are `RECORD_TOOLS` of `src/flowgraph/mcp/record.py`.

S-0380 adds the tool `config_unset` (directory, key): it runs `fgraph config unset` of the key, and refuses the keys of `HeldKey` of `src/flowgraph/mcp/record.py` as a tool error with the configuration unchanged, its one line ``refused: KEY is the developer's to clear; run `fgraph config unset KEY` yourself``. A word that begins with a dash is refused as the other tools refuse it. It is a write, served as one.

S-0187 adds the tools terms and relate: `terms` (`directory`) and `relate` (`directory`, `first`,
`kind` -- is-a or part-of -- `second` and `remove`, true to take the relation back, false by default). `terms` gives the JSON list of
`fgraph terms --format json`; it is served beside `relate` in `TERM_TOOLS`, not among the five reads
of `READ_TOOLS`. `relate` is written on main alone and
is refused on the branch of a work item as the command is, its one line a tool error. The relation
is read back with the tool `about` of either term (`is_a`, `part_of`, `kinds`, `parts`); the brief
of a work item lists its terms with their meanings and no relation. The tools are `TERM_TOOLS` of
`src/flowgraph/mcp/terms.py`.

### Wire

The probe is a server of about 120 lines on the standard library and pydantic: it reads one
JSON-RPC 2.0 message a line on stdin, writes one reply a line on stdout and logs every line
read and every reply written to a file of its own, since the client keeps its stderr. Its
tools run fgraph in process, `run()` of `src/flowgraph/cli.py` with the effects `main()` gives
it but width and height, `write` and `write_error` appended to lists, in the directory a call
names: `status` (argv `status --format json`; the argument `directory`) and `start` (the
arguments `directory`, `id` and an optional `agent: str | None = None`). Each inputSchema is
the `model_json_schema()` of a pydantic model with `extra="forbid"`. A call whose `run()` exits
2 is answered with the last line of its error output and `isError: true`.

The client is Claude Code 2.1.332 (`claude --version` printed `2.1.332 (Claude Code)`), run in
print mode with a config file of the probe and nothing of the configuration of the developer,
with the model haiku (it reported itself as `claude-haiku-5-5`):

```sh
claude -p '<a prompt naming the tool and its arguments>' \
  --mcp-config local/scratch/q2/mcp.json --strict-mcp-config \
  --allowedTools mcp__fgraph__status mcp__fgraph__start \
  --model haiku --output-format json < /dev/null
```

`mcp.json` is `{"mcpServers": {"fgraph": {"type": "stdio", "command": "<a script that runs
the probe>", "args": []}}}`. `claude mcp add` was never run. The record of each run is a
throwaway git repository with `[development] enabled = true` in its `config.toml`, a Story
and a Task. The identity of git came from `GIT_AUTHOR_NAME`, `GIT_AUTHOR_EMAIL`,
`GIT_COMMITTER_NAME` and `GIT_COMMITTER_EMAIL` in the environment of the `claude` run, which
the client passed on to the server (two runs without them were answered by the probe with the
error line of git, see the tool error below).

Each message the client sent, in the order sent and as logged, with the reply of the probe
(the ids and keys as logged; long values cut):

```sh
-> {"jsonrpc":"2.0","id":"server-discover-probe-1","method":"server/discover","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientInfo":{"name":"claude-code","version":"2.1.332",...},"io.modelcontextprotocol/clientCapabilities":{...}}}}
<- {"jsonrpc":"2.0","id":"server-discover-probe-1","error":{"code":-32601,"message":"Method not found"}}
-> {"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{"roots":{"listChanged":true},"elicitation":{"form":{},"url":{}}},"clientInfo":{"name":"claude-code","version":"2.1.332",...}},"jsonrpc":"2.0","id":0}
<- {"jsonrpc":"2.0","id":0,"result":{"protocolVersion":"2025-11-25","capabilities":{"tools":{}},"serverInfo":{"name":"fgraph","version":"0.0.0"}}}
-> {"jsonrpc":"2.0","method":"notifications/initialized"}
-> {"method":"tools/list","jsonrpc":"2.0","id":1}
<- {"jsonrpc":"2.0","id":1,"result":{"tools":[{"name":"status",...},{"name":"start",...}]}}
-> {"method":"tools/call","params":{"name":"status","arguments":{"directory":"<dir>"},"_meta":{"claudecode/toolUseId":"toolu_...","progressToken":2}},"jsonrpc":"2.0","id":2}
<- {"jsonrpc":"2.0","id":2,"result":{"content":[{"type":"text","text":"<the JSON of status>"}]}}
-> {"method":"tools/call","params":{"name":"start","arguments":{"directory":"<dir>","id":"S-0009"},"_meta":{...}},"jsonrpc":"2.0","id":3}
<- {"jsonrpc":"2.0","id":3,"result":{"content":[{"type":"text","text":"fgraph: error: no Story S-0009 in the record"}],"isError":true}}
```

What the log shows (OBSERVED), against what the coordinator's probe saw on 2.1.331:

- The client first sends `server/discover` with the string id `server-discover-probe-1` and
  `_meta` naming the protocol version `2026-07-28`, takes the error -32601 and falls back to
  `initialize` 8 ms later: as seen on 2.1.331.
- `initialize` is sent with the id `0`, a number that is 0: a request, never a notification
  (the probe tests `"id" not in message`, not `not id`). Its `protocolVersion` is
  `2025-11-25`; its `capabilities` are `roots` and `elicitation`; a server reads from its
  params the `protocolVersion` alone.
- `notifications/initialized` has no id and takes no reply; `tools/list` follows at once with
  the id 1 and no `params`.
- `tools/call` has the ids 2, 3, ...; its params hold `name`, `arguments` and `_meta` (the keys
  `claudecode/toolUseId` and `progressToken`, the token being the id of the call), which a
  server ignores. The `arguments` hold what the model wrote.
- The client sent no `ping` and no other method in these runs.
- The end: the client closed stdin of the server, the probe read the end of its input (logged
  as `EOF stdin closed`) and `claude -p` ended. The exit status of the server was NOT
  observed through the client: the script that runs the probe never wrote its line after the
  end of `uv run python` (no `exit=` line, and neither the probe nor a `trap` of the script
  logged a signal), so the client ended it with the end of the print-mode process. Run alone
  with an empty stdin the probe exits 0 (`printf '' | script; echo $?` printed 0). The
  coordinator's "the server exits 0" is therefore confirmed for the probe alone, not as the
  client saw it.

What differs from the coordinator's probe: the version of the client (2.1.332), nothing else.

#### Schemas written by pydantic, an optional argument

`tools/list` answered, for `start` (the `model_json_schema()` of the model, `extra="forbid"`):

```sh
{"name":"start","description":"Start a work item or Task","inputSchema":{"additionalProperties":false,"properties":{"directory":{"title":"Directory","type":"string"},"id":{"title":"Id","type":"string"},"agent":{"anyOf":[{"type":"string"},{"type":"null"}],"default":null,"title":"Agent"}},"required":["directory","id"],"title":"Start","type":"object"}}
```

The client took the two tools as `mcp__fgraph__status` and `mcp__fgraph__start`, and the model
called `start` with the optional argument and without it:

```sh
-> {"name":"start","arguments":{"directory":"<rec1>","id":"S-0001","agent":"alice"},...}
<- {"content":[{"type":"text","text":"started S-0001\nbranch wi/S-0001-a-thing-works in <worktree>\n"}]}
-> {"name":"start","arguments":{"directory":"<rec2>","id":"S-0001"},...}
<- {"content":[{"type":"text","text":"started S-0001\nbranch wi/S-0001-a-thing-works in <worktree>\n"}]}
```

With `agent`, the status of the record then listed `"agent": "alice"` on the item. The anyOf of
string and null was accepted by the client; the model left the argument out when it was not
asked for it. (The model was asked for `agent` as a number, 7: it sent the string `"7"`; the
number was not tried.)

#### A tool error as the model is given it

A refusal of fgraph is the reply `{"content":[{"type":"text","text":"<the last line of its
error output>"}],"isError":true}`. The model quoted the text verbatim in each of the four
refusals it was given:

```sh
fgraph: error: no Story S-0009 in the record
fgraph: error: T-0001 cannot start: S-0001 is in Backlog
fgraph: error: --agent names the agent of a work item: T-0001 is a Task
fatal: empty ident name (for <user@host>) not allowed
```

The last is a finding about fgraph: with no git identity in the environment of the server,
`run()` returned 2 and the last line of its error output was a line of git, not of fgraph; the
model read it as a request to set the git identity and said it would not change the
configuration. The client took `isError: true` as an error of the tool, not of the protocol,
and the model went on to its next call. An argument the schema forbids, sent straight to the
probe with no client (`extra="forbid"`), was answered with `isError: true` and the several
lines of pydantic (`ValidationError: 1 validation error for Start\nbogus\n  Extra inputs are
not permitted ...`); a client run did not send one.

#### A result of about 384 KB

`tools/call status` with the directory of the checkout of flowgraph itself (`status --format
json` of main), on 2026-11-25:

```sh
<- {"jsonrpc":"2.0","id":2,"result":{"content":[{"type":"text","text":"{\n  \"buckets\": [ ...
```

The reply line was 454332 bytes (the text 417348 characters in 11076 lines: the record of main
had grown since the 384268 bytes measured earlier). The session was REFUSED the result inline:
the model was given `Error: result (417,348 characters across 11,076 lines) exceeds maximum
allowed tokens. Output has been saved to <a file under ~/.claude/projects/.../tool-results/>`,
followed by advice to grep the file or read it in chunks of about 229 lines; the model did not
open it. The error holds no part of the JSON. The bound is the variable `MAX_MCP_OUTPUT_TOKENS`
of Claude Code, whose default is 25,000 tokens (the documentation,
https://code.claude.com/docs/en/mcp, "MCP output limits and warnings": "the default maximum is
25,000 tokens", with a warning of the transcript viewer at 10,000; the constant 25000 is also
the fallback of the function that reads the variable in the binary 2.1.332). The same page
says a successful text result longer than 50,000 characters is saved to a file whatever its
token count, unless the tool declares `anthropic/maxResultSizeChars` (not tried). Consequence:
a tool that returns a whole record, as status of this repository, cannot be read in one call.
The run took 28 s.

#### claude mcp serve, as a second reference

`claude mcp serve` (2.1.332) driven from a python script that writes a line a message
(`local/scratch/q2/drive_serve.py`, standard library only), one session for each version:

```sh
-> initialize {"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"drv","version":"0"}}
<- {"result":{"protocolVersion":"2025-06-18","capabilities":{"tools":{"listChanged":true}},"serverInfo":{"name":"claude/tengu","version":"2.1.332"}},"jsonrpc":"2.0","id":1}
-> initialize {"protocolVersion":"1999-01-01",...}
<- {"result":{"protocolVersion":"2025-11-25","capabilities":{"tools":{"listChanged":true}},"serverInfo":{"name":"claude/tengu","version":"2.1.332"}},"jsonrpc":"2.0","id":1}
-> notifications/initialized
<- (none)
-> tools/list
<- {"result":{"tools":[{"name":"Agent","searchHint":...,"aliases":["Task"],"maxResultSizeChars":100000,"description":...,"inputSchema":...},{"name":"Bash",...},...]},...}
-> nosuch/method
<- {"jsonrpc":"2.0","id":3,"error":{"code":-32601,"message":"Method not found"}}
-> tools/call {"name":"NoSuchTool","arguments":{}}
<- {"jsonrpc":"2.0","id":4,"error":{"code":-32603,"message":"Tool NoSuchTool not found"}}
-> tools/call {"name":"Read","arguments":{"file_path":123,"bogus":1}}
<- {"result":{"content":[{"type":"text","text":"Tool Read arguments failed schema validation: [ ... invalid_type at file_path, unrecognized_keys bogus ]"}],"isError":true},"jsonrpc":"2.0","id":5}
-> tools/call {"name":"Read","arguments":{"file_path":"/nonexistent/file.txt"}}
<- {"result":{"content":[{"type":"text","text":"File does not exist. Note: your current working directory is <cwd>."}],"isError":true},"jsonrpc":"2.0","id":6}
-> tools/call {"name":"Read","arguments":{"file_path":"<a file>"}}
<- {"result":{"content":[{"type":"text","text":"{\"type\":\"text\",\"file\":{...}}"}]},"jsonrpc":"2.0","id":7}
-> ping
<- {"result":{},"jsonrpc":"2.0","id":8}
```

- 2025-06-18 is answered with 2025-06-18; 1999-01-01 with 2025-11-25.
- `capabilities` is `{"tools":{"listChanged":true}}`; `serverInfo` is `claude/tengu`.
- An unknown method is -32601; an unknown tool is the JSON-RPC error -32603; arguments the
  schema refuses and a failed tool are a result with `isError: true`; a success is
  `{content:[{type:"text",text}]}` with no `isError`.
- `tools/list` is one line of 103669 bytes and lists 26 tools, with keys a client needs not
  read (`searchHint`, `aliases`, `backgrounding`, `maxResultSizeChars`).
- With stdin closed it exited 0 within 0.02 s (0.06 s in the session that stopped after
  `initialize`) and wrote nothing to stderr.

What differs from the coordinator's probe: the version of claude (2.1.332), nothing else.

### Where a call is written

The probe of Wire, given more tools (`status`, `start`, `note`, `complete`, `land`, each argument
`directory` and the arguments of its command), driven from a python script
(`local/scratch/q2/drive_where.py`) that writes a message, reads its reply and runs git between
two calls. The record is a throwaway repository under `local/scratch/q2/`, built by a script
with the development on, `gate = "echo gated"`, one Story S-0001 and one Task T-0001 added
with `--output "changed: work.txt"` and `--check "echo checked && test -f work.txt"`; its
commits and those of the work are identified by `GIT_AUTHOR_NAME`, `GIT_AUTHOR_EMAIL`,
`GIT_COMMITTER_NAME` and `GIT_COMMITTER_EMAIL` of the run, never `git config`. One server
was started once and made, each call naming its directory, with the commit each left (the
rows are those of the table Who writes what of Persistence):

| Call, its directory | Commit left | Row of Who writes what |
|---|---|---|
| `start S-0001`, main | `fgraph: start S-0001 in the record` on main; the branch `wi/S-0001-a-thing-works` and its worktree made at that commit | start a work item: `main` |
| `start T-0001`, the worktree | `fgraph: start T-0001 of S-0001 in the record` on the branch | start ... its Tasks: its branch |
| `note T-0001 --progress`, the worktree | `fgraph: note T-0001 of S-0001 in the record` on the branch | note a progress line ...: its branch |
| (git add and commit of `work.txt` in the worktree, between two calls) | `feat: work` on the branch | -- |
| `complete T-0001 --commit <sha>`, the worktree | `fgraph: complete T-0001 of S-0001 in the record` on the branch, after `feat: work` | complete ... its Tasks: its branch |
| `status`, the worktree | none (a read) | `status` lists the record of main (`LISTS_MAIN`) |
| `land S-0001 --message`, main | `feat: land S-0001` then `fgraph: complete S-0001 in the record` on main | land the work item: `main` |

Each commit was where the row says; `main` held no commit of the Tasks until the landing
merged the branch. Three more facts, OBSERVED on the same runs:

- A call must name the directory of the row: `complete S-0001` and `land S-0001` named the
  worktree were refused as `S-0001 completes on main, in <main>: <worktree> is on
  wi/S-0001-a-thing-works` and `S-0001 lands on main: <worktree> is on wi/S-0001-a-thing-works`,
  exit 2, answered `isError: true`; run with the directory of main they landed. A Task is
  written in the worktree and a work item landed on main: a tool takes the directory because
  the row differs by the command, one server serves both.
- `status` run in the worktree lists the record of main (LISTS_MAIN, S-0141): in the run where
  `fgraph add story` was run on main after the branch was made, the status from the worktree
  listed `S-0002`, which the branch does not hold.
- A start of a Task before its work item is started, in backlog, is refused with a line of
  its own (`T-0001 cannot start: S-0001 is in Backlog`), a refusal like the others.

#### Seconds of a call

One call, in process (`run()` of `src/flowgraph/cli.py`) and as a child process
(`python -m flowgraph.cli`, the same `argv` and directory, its output and error output
captured), on this machine on 2026-11-25, `uv run` Python 3.14.7, the calls of the table:

| Mode | A call that wrote | Import of `flowgraph.cli` |
|---|---|---|
| in process | 0.10 to 0.23 s (start 0.10-0.14, note 0.10-0.15, complete 0.14-0.22, land 0.20-0.23, status 0.13-0.18) | paid once, at the start of the server: `initialize` answered 0.33 to 0.36 s after the script was spawned |
| child process | 0.42 to 0.72 s (start 0.50-0.65, note 0.52-0.63, complete 0.60-0.72, land 0.67, status 0.59-0.60) | `python -c 'import flowgraph.cli'` printed 0.38, 0.42 and 0.38 s |

A refused call took 0.03 to 0.14 s in process and 0.42 to 0.55 s as a child.

What differs from the coordinator's probe (0.2 to 0.5 s in process, 0.9 to 1.5 s as a child,
the import alone 1.0 s): every number is lower here, the import being 0.4 s, not 1.0 s; the
order is the same: a child process costs about four times a call in process and pays the import
each time.

#### fd 0 and fd 1 of the server

The check of a Task and the gate of a landing are run by `run_gate` of
`src/flowgraph/development/gate.py`, `subprocess.run(command, shell=True, cwd=directory)`
with no `stdin`, `stdout` or `stderr`, so they inherit fd 0 and fd 1 of the server. OBSERVED, a
check `echo "check fd0=$(readlink /proc/$$/fd/0) fd1=$(readlink /proc/$$/fd/1)"`:

```sh
# the probe as it is, in process
check fd0=pipe:[31375083] fd1=pipe:[31375084]    <- a line on stdout of the server, before the reply of the call
# the probe that, before it reads, keeps os.dup(0) and os.dup(1) for the protocol,
# points fd 0 at /dev/null (os.dup2) and fd 1 at fd 2 (os.dup2)
check fd0=/dev/null fd1=<the file that stderr of the server is>
```

- Without the keeping the output of the check was a line of stdout of the server, `checked`,
  written before the reply of `complete`, and the gate of `land` wrote `gated` the same way: a
  line that is no JSON-RPC message; a call answered with two lines. A check that reads (a
  `read`, a `head`, a `cat`) reads the messages of the client from the same pipe: fd 0 is the
  pipe of the protocol (reading was not tried; the readlink shows the pipe).
- With the keeping, `checked` and `gated` went to stderr of the server, every line of stdout was
  a reply (`lines-on-stdout=1` for each call), and fd 0 of a check is /dev/null, which ends a
  read at once. The probe reads and writes the protocol on the duplicates (`os.fdopen`).
- As a child process the output of the check is captured with the output of fgraph, and the
  text of the call was `checked\ncompleted T-0001 of S-0001 at <sha>\n`: the output of the
  check, then the line of fgraph; for `land`, `gated\nlanded S-0001 at <sha>\nrun: w -> t\n`.
  In process the reply's text holds the line of fgraph alone.

#### No lock between calls

While the server was open, `fgraph add story` run on main by the command line (a second
process, `uv run fgraph add story ...`) exited 0 and printed `added S-0002`, and the commit
`fgraph: add S-0002 in the record` is on main. The lock of B-0035 is taken by each write of
`run()` at its start and given back at its commit (`lock_files` of `src/flowgraph/record/lock.py`,
`takes_lock` of `src/flowgraph/parser/locked.py`), so a server in process holds none between
two calls: a write of the command line made while the server runs is not refused. A call of the
server made while the command line writes would wait up to ten seconds, as Persistence says of
every write (INFERRED from the lock, not run here).

#### Verdict

One server, the directory each call names. The writes of main and those of the worktree of a
work item differ by the directory of the call and by the command, as the table Who writes what
says, never by a process: each of the seven calls above wrote where its row says from one
server started once, and the two calls that named the wrong directory were refused by fgraph
in one line. A server per worktree buys nothing: it would have to be started for each branch,
and `status` is the same call from either. In process a call costs 0.1 to 0.2 s against 0.4 to
0.7 s as a child process, on condition that the server keeps fd 0 and fd 1 for the protocol
before it reads and points them at /dev/null and stderr, which a child process would not need.

What differs from the coordinator's probe: the seconds (lower), nothing else; the rows, the
commits, LISTS_MAIN, the check on fd 1 of the server, the keeping of the descriptors and the
write of the command line while the server was open all agree.

### The mcp package

Resolved on 2026-11-25 without installing it, in `local/scratch/q2/`:
`printf 'mcp\n' | uv pip compile - --python-version 3.14 --quiet`, on the index of PyPI, which
answered; `pyproject.toml` and `uv.lock` were not touched, and nothing was added, installed or
cached into the venv of flowgraph.

- Version and license (OBSERVED, `https://pypi.org/pypi/mcp/json`): `mcp` 2.3.0, uploaded
  2026-10-02, summary "Model Context Protocol SDK", license MIT (the classifier `License :: OSI
  Approved :: MIT License`), `requires_python >=3.10`; a wheel of 368,664 bytes, and an sdist of
  4,171,955 bytes. Its extras are `cli` (typer, python-dotenv) and `rich`.
- What it pins for Python 3.14 on this machine (Linux): 28 packages with `mcp` itself, 27
  besides it: annotated-types, anyio, attrs, cffi, click, cryptography, h11, httpcore2, httpx2,
  idna, jsonschema, jsonschema-specifications, mcp-types, opentelemetry-api, pycparser,
  pydantic, pydantic-core, pyjwt, python-multipart, referencing, rpds-py, sse-starlette,
  starlette, truststore, typing-extensions, typing-inspection and uvicorn. `mcp` pins
  `mcp-types==2.3.0`, exactly.
- Those fgraph holds already, by `uv.lock` (OBSERVED): 5 of the 27 -- pydantic and the four
  packages of pydantic (pydantic-core, annotated-types, typing-extensions,
  typing-inspection); `tomli-w` is held and `mcp` does not ask for it. The pins agree with
  the lock: pydantic 2.14.4 is that of `pyproject.toml`, and `mcp` asks `pydantic>=2.12.0`.
- Beyond them: 22 packages new to every install, and `mcp` itself, 23 in all: anyio, attrs,
  cffi, click, cryptography, h11, httpcore2, httpx2, idna, jsonschema,
  jsonschema-specifications, mcp-types, opentelemetry-api, pycparser, pyjwt,
  python-multipart, referencing, rpds-py, sse-starlette, starlette, truststore, uvicorn and mcp.
  Three of them are built code and not pure Python (INFERRED from what the projects ship:
  cffi, cryptography and rpds-py publish wheels per platform). The runtime of `uv.lock` today is 6
  packages (tomli-w, pydantic and its four); with `mcp` it is 29, the new ones 23.
- As a dependency of fgraph (the `dependencies` of `pyproject.toml`) the 23 are shipped to every
  user, those who never run `fgraph mcp` among them. As an extra (`pip install
  flowgraph[mcp]`, `[project.optional-dependencies] mcp = ["mcp>=2.3,<3"]`) they are shipped
  to those who ask for it; `fgraph mcp` without them would refuse in one line, as the other
  refusals do, and the command is still listed in `fgraph --help` (INFERRED: a command that is
  not listed when the package is missing would need the parser to import it, and the parser
  imports nothing of the package today). The refusal would be written by fgraph and
  tested without the package, the one case an extra adds to the tests.

What it would replace of the probe (a probe of 122 lines on the standard library and pydantic,
answering `initialize`, `ping`, `tools/list`, `tools/call`, -32601 for the others, and giving a
notification no reply): the framing of JSON-RPC, a line a message read and written; the
negotiation of the version, a list of four dates and one default; the schemas of the tools,
which pydantic already writes (`model_json_schema()`), the same in both. What the probe did
not need, and `mcp` would add: its transports (streamable HTTP and SSE, on starlette, uvicorn
and sse-starlette), its authorization (pyjwt, cryptography, httpx2 and truststore), its
runtime (anyio, an event loop: the core of fgraph is synchronous, so each `run()` would be
called from a thread or in a worker and the same descriptors would be kept all the same),
the types of the protocol (`mcp-types`) and their validation by pydantic, the observability
(opentelemetry-api). Its class `Server` or `FastMCP` would not keep fd 0 and fd 1 from the
check of a Task: that stays the code of fgraph (the previous part), so what it saves is the
framing and the negotiation (the loop and `handle` of the probe), and nothing of the I/O.

The verdict against the runtime of `pyproject.toml`, pydantic and tomli-w alone (INFERRED from
the counts above and the probe of Wire): written by hand. A server of stdio needs four
methods, the answer -32601 and about 120 lines, which a client of the 2025-11-25 protocol, as Claude Code 2.1.332
and `claude mcp serve` both did, answered with no more; `mcp` as a dependency takes the runtime
from 6 packages to 29 for a transport nobody asked for, three of them built, and `mcp` as an
extra pays that for the one who asks and splits the tests in two (with it and without). The
verdict would change if a client demanded what the probe does not do (the lists of resources,
prompts or tasks, or a progress notification the model reads), or an HTTP transport: then an
extra is the way, never a dependency. Not tried: the API of `mcp` itself, which this Task did
not install.

### Answer

Yes: one stdio server of the Model Context Protocol, written on the standard library and
pydantic alone, lists the commands of fgraph as tools and makes both the writes of main and
those of the worktree of a work item (OBSERVED in Wire and Where a call is written: the probe
was listed, called and answered by Claude Code 2.1.332, and wrote on main and on the branch
of a started work item from one process started once).

The three things the decision names:

- The server is written by hand, on the standard library and pydantic: not on `mcp` as a
  dependency (6 packages of runtime become 29) and not as an extra, which the probe gives no
  reason for (The mcp package). The verdict changes if a client demands resources, prompts,
  tasks or an HTTP transport.
- A call is written by the directory it names: one server for main and every worktree, never
  one per worktree. The directory is an argument of every tool; a Task is written in the
  worktree and a work item completed or landed on main, and the refusal of fgraph when a call
  names the wrong one is one line (Where a call is written).
- The client the probe was run with is Claude Code 2.1.332, in print mode with `--mcp-config`
  and `--strict-mcp-config` and no `claude mcp add`; `claude mcp serve` of the same version is
  the second reference of the replies. The coordinator's probe of 2.1.331 saw the same wire.

The design the Stories of F-0022 are built on:

- Modules: a package of the server apart from the commands, `mcp` of `src/flowgraph/`: the
  framing and the methods (`initialize`, `ping`, `tools/list`, `tools/call`; a notification
  gets no reply, any other method -32601 with the id of the request), the tools, and the
  effects the server is given, as `main()` gives them to `run()`. The server is of READS of
  `src/flowgraph/parser/locked.py` and takes no record: it locates none, each call names its
  directory, and it holds no lock between calls.
- A tool per command, each with `directory` and the arguments of its command, its inputSchema
  the `model_json_schema()` of a pydantic model with `extra="forbid"`, an optional argument
  written `x: str | None = None` (anyOf string and null, which the client took), none taking
  `--approved`.
- Each call is a run of fgraph in process: `run()` of `src/flowgraph/cli.py` in the directory
  named, given the effects of `main()` but width and height, with `write` and `write_error`
  appended to lists; the reply is `{content: [{type: text, text: <the output>}]}`.
- A refusal (exit 2) is returned as its last line of error output with `isError: true`, as
  the model read it and quoted it; an argument the schema refuses is a result with `isError:
  true` too, as `claude mcp serve` does, never a protocol error; an unknown method is -32601.
  Since B-0038 a git step that git refuses for no identity is one line of fgraph, the
  refusal a tool returns: `fgraph: error: git has no identity to commit with: set user.name and user.email`.
  A git step refused for another reason still ends in the error output of git.
- The streams of the protocol are kept from the check and the gate: before it reads, the
  server keeps `os.dup(0)` and `os.dup(1)` for the protocol, points fd 0 at /dev/null and fd 1
  at fd 2 (`os.dup2`), so `checked` and `gated` go to stderr and every line of stdout is a
  reply; a child process is not taken, being four times slower and needing no keeping.

Two facts the Stories do not state, found by the probe (the answer holds with them):

- The result of `status --format json` of this repository is 417 KB; Claude Code refused it
  inline at its default of 25,000 tokens (`MAX_MCP_OUTPUT_TOKENS`) and saved it to a file. The
  json of `status` lists every item whether or not `--all` is given, so the tool `status`
  gives the model nothing here unless it takes a cut or declares `anthropic/maxResultSizeChars`
  (not tried): the Story of the tool `status` writes which it does. S-0170 settled it with the
  short document, measured on the record of flowgraph on 2026-11-30 at 23,626 characters against
  502,119 whole.
- `complete` and `land` of a work item name the directory of main, and the Tasks the worktree:
  the tools `complete` and `land` take `directory` as the others do, and the model must name
  the one of the row of Who writes what.

The one sentence the landing gives as `--decision`: Yes, a stdio server written by hand on the
standard library and pydantic (not mcp, as a dependency or an extra) lists the commands of
fgraph as tools, one server for main and every worktree with each call naming its directory,
each call a run of fgraph in process with fd 0 and fd 1 kept for the protocol, probed with
Claude Code 2.1.332 (docs/domain-model.md, Tools over stdio: Wire, Where a call is written,
The mcp package).

## Read index

Q-0005 (Spike of F-0034) asks: once U-0018 has cut the repeated reads, does a SQLite index
under `.fgraph/.cache/`, refreshed for a file when the hash of its content changes, answer
fgraph status, show and about in less time than parsing each file of the record once, on the
record of flowgraph and on a synthetic one of 1,500 files? The bar of a yes is the Decision of
2026-11-30 on F-0034: the reads faster with the index, warm, on both records, the build from
none said beside. This part measures the reads; the parts after it measure what keeps the
index true, what a read that writes it meets, where it lives, and answer.

### Reads measured

All numbers are the best of three runs, taken on 2026-12-01 on Python 3.14.7, ext4, WSL2, and
the machine was NOT idle: other lanes ran test suites at the same time (load average 1.6 to
4.3 over the runs; `uptime` printed 1.57 before the first command table, 3.90 before the part
table and 4.30 after the last run), so each time is a ceiling and the ratios are what to read.
The probes are throwaways under `local/scratch/a1/`, on the standard library and flowgraph.

How the records are made:

- `record`: a copy of `.fgraph/` of this worktree (`cp -r`, never indexed in place): 347 item
  files (41 of them Features), 22 terms, `queue.toml` and `config.toml`, 371 files, 3.36 MB.
  It sits inside the git worktree of Q-0005, so the commands read the git state of that
  worktree; the same for every column.
- `synthetic`: the copy whose `items/` gains four whole copies of every item file (347 x 5 =
  1,735 item files, so at least 1,500), each id `[SUBQFT]-dddd` shifted by 1000 times the
  number of the copy in the name of the file and in its text, so the relations of a copy name
  files of the same copy; terms, `config.toml` and `queue.toml` copied once: 1,759 files,
  16.77 MB with the terms. `fgraph status` there exits 0, no change of the probe needed.

The index of the probe: `local/scratch/a1/<record>.sqlite3`, one table `parse (sha256 TEXT
PRIMARY KEY, data TEXT)`, the parse written as JSON with each datetime, date and time as a
table of one key `$datetime`, `$date` or `$time` to its isoformat, decoded by an `object_hook`.
`tomllib.loads` is replaced by a wrapper that hashes the text, selects the row, decodes it on a
hit and parses and inserts on a miss -- the work the index of the Stories does at a read, under
the real commands. Decode check: the repr of the decoded parse equals that of `tomllib.loads`
for every file of both records (371 of 371 and 1,759 of 1,759) and for a file of offset, local
and fractional datetimes, a date, a time, `inf`, `-inf` and `nan`: equal.

A command is `run()` of `src/flowgraph/cli.py` in process with the effects `main()` of
`src/flowgraph/entry.py` gives it, `write` and `write_error` appended to lists, each run in a
fresh interpreter; the seconds are those of `run()` alone. The import of `flowgraph.cli` took
0.19 to 0.35 s here (about 1.0 s on 2026-11-25) and is not in the seconds. The commands:
`fgraph status`, `fgraph show S-0173` (a Story with Tasks) and `fgraph about bucket` (a term).

TOML parses of one command, counted by a wrapper of `tomllib.loads` (by the sha256 of the
text):

| Command | record: parses / files / most one file | synthetic: parses / files / most one file |
|---|---|---|
| status | 1,678 / 371 / 5 | 8,290 / 1,759 / 5 |
| show S-0173 | 2,290 / 370 / 8 | 11,350 / 1,758 / 8 |
| about bucket | 5,293 / 370 / 16 | 26,189 / 1,758 / 16 |

So with U-0018 completed one status parses each file about 4.5 times, not once (22,801 parses
for 288 files, about 79 each, on 2026-11-25), and an about parses a file up to 16 times. The
record read once is therefore a floor under today's command, not what it does.

The pieces, in ms, best of three, `uptime` load 3.9 to 4.2 (other lanes running suites):

| What | record (371 files) | synthetic (1,759 files) |
|---|---|---|
| read of the bytes of every file | 6.6 | 36.2 |
| sha256 of the bytes (read and hash) | 5.4 | 38.5 |
| `tomllib.loads` of each (text held) | 320.7 | 1,768.7 |
| `tomllib` and HELD_ITEM of each item file (a) | 353.4 | 1,785.1 |
| JSON decode of every parse | 16.8 | 77.8 |
| JSON encode of every parse | 19.9 | 135.3 |
| read of each through the index: bytes, sha256, one select, one decode | 20.6 | 150.6 |
| build from none, one transaction per file, WAL, synchronous NORMAL (b) | 477.1 | 2,407.6 |
| build from none, one transaction per file, WAL, synchronous FULL (b) | 2,324.9 | 10,798.1 |
| index file | 3.78 MB | 18.77 MB |

(a) The 41 Feature files of `items/` are refused by HELD_ITEM (they have their own model); the
time is of the parse of every item file with the validation of 306 work items and the refusal
of the 41 (1,530 and 205 for the synthetic record). (b) The build includes the parse of every
file (the 321 and 1,769 ms above) and the encode.

Against the draft of 2026-11-25 (313 and 1,768 files, two suites loading the machine): the
bytes 3.6 and 17.5 ms there, 6.6 and 36.2 here (the files are more and larger: 3.36 and
16.77 MB against 2.34 and 14.0); `tomllib.loads` 359 and 1,791 ms there, 321 and 1,769 here,
the same within the load; with HELD_ITEM 372 and 1,881 there, 353 and 1,785 here; the JSON
decode 12 and 76 there, 17 and 78 here; through the index 42 and 183 there, 21 and 151 here;
the index file 2.7 and 15.9 MB there, 3.78 and 18.77 here; the build from none 2.5 s FULL and
1.0 s NORMAL for 313 files there, 2.3 s and 0.48 s for 371 here. Confirmed in substance: a FULL
build costs 6 to 7 times the parses it stores, NORMAL about 1.5 times.

The seconds of each command whole, `run()` in process, best of three, `uptime` load 1.6 to 4.3:

record (371 files):

| Command | read as today | each file once (memo) | index warm | index from none |
|---|---|---|---|---|
| status | 1.363 | 0.544 | 0.392 | 0.765 |
| show S-0173 | 1.838 | 0.593 | 0.463 | 0.781 |
| about bucket | 3.898 | 1.062 | 1.036 | 1.690 |

synthetic (1,759 files):

| Command | read as today | each file once (memo) | index warm | index from none |
|---|---|---|---|---|
| status | 8.646 | 2.925 | 2.343 | 3.983 |
| show S-0173 | 12.806 | 3.670 | 2.666 | 4.757 |
| about bucket | 27.450 | 6.877 | 7.051 | 9.370 |

The columns: "read as today" is the command unchanged, after U-0018; "each file once (memo)" the same
command with `tomllib.loads` wrapped by a dictionary of the parse by the sha256 of the text for
the life of the command, the floor the hypothesis names (it still reads and hashes every file
and validates it at each read); "index warm" the index built before, no miss (hits 1,678,
2,290 and 5,293 for the record, 8,290, 11,350 and 26,189 for the synthetic one); "index from
none" the index deleted before the command, which then misses once per file (371 and 1,759
misses, one insert each). A second set of the two middle columns for about on the synthetic
record, interleaved at load 4.1 to 4.3: memo 6.826, 6.569, 6.999 s, warm 7.602, 7.331,
7.679 s -- the order is the same.

What the tables say:

- The index is far faster than the command as it reads today: 3.5 and 3.7 times on status
  (1.363 to 0.392 s on the record, 8.646 to 2.343 s on the synthetic one), 4.0 and 4.8 on
  show, 3.8 and 3.9 on about.
- It is not faster than the record read once on every command. It wins on status and show by
  0.15 and 0.13 s on the record and 0.58 and 1.00 s on the synthetic record: the saving is the
  one parse of each file (0.32 and 1.77 s), less what a hit costs. It ties on about on the
  record (1.036 against 1.062 s) and LOSES on about on the synthetic record (7.05 against 6.88
  s, and 7.33 against 6.57 s in the second set): the 26,189 reads of about each cost a select
  and a JSON decode (a parse repeated 16 times is now a decode repeated 16 times), more than the
  1,758 parses the index spares.
- The first command after the index is deleted, and the first in a new worktree, is faster than
  the command as it reads today (0.765 against 1.363 s on status, 3.983 against 8.646 s) but
  slower than the record read once on every command and both records (0.765 against 0.544 s,
  3.983 against 2.925 s on status): the misses cost one transaction each.
- A memo for the life of one command, which needs no file, no folder, no invalidation and no
  lock, gives 2.5 to 4.0 times on every command on both records from the command as it reads
  today, and the warm index adds 1.0 to 1.4 times on top of it where it wins at all.

### Invalidation

What keeps a row true to its file: the hash of the bytes at every read, a stat alone, or a stat
then the hash. Measured on 2026-12-01 on the two copies of Reads measured, best of three, in ms,
`uptime` load 1.5 to 1.9 (other lanes running suites, so a ceiling):

| What, for every file once | record (371 files) | synthetic (1,759 files) |
|---|---|---|
| `os.stat`, size and mtime_ns | 0.6 | 4.4 |
| sha256 of the bytes (read and hash) | 4.5 | 27.2 |
| stat then read and hash | 5.5 | 33.4 |
| for comparison: `tomllib.loads` of each (Reads measured) | 320.7 | 1,768.7 |

The draft of 2026-11-25 saw sha256 6.4 and 35.8 ms and stat 1.6 and 10.6 ms for 313 and 1,768
files; here the hash is 4.5 and 27.2 ms and the stat 0.6 and 4.4, the same order under another
load. The hash of a whole pass is 1.4 and 1.5 percent of the parses it replaces; the stat
saves 3.9 and 22.8 ms of it. A command reads a file up to 16 times (Reads measured), so a hash
at every read is up to 16 passes of it: 72 and 435 ms for about, 1.8 and 1.6 percent of the
3.9 and 27.5 s of about as it reads today, and 6 percent of its 7.05 s warm on the synthetic
record.

What a stat misses, each probed (the file system is ext4, which `stat -f -c %T` names
ext2/ext3):

- A file rewritten with other bytes of the same size and its mtime put back by `os.utime` (as
  `cp -p`, `touch -r` and `rsync -t` leave it): size and mtime_ns equal, so a stat alone serves
  the old row; the sha256 differs and the hash refuses it. Probed: stat equal = True, sha256
  equal = False.
- Two writes of the same size within one tick of the mtime: the mtime of this file system moves
  in steps of 3,999,998 to 4,000,000 ns (a tick of 4 ms; 51 distinct values in 200 ms of
  writes). Two writes of one size back to back left the same st_mtime_ns in 1,759 of 2,000
  tries (88 percent). A write by fgraph and a second by a hook or an agent within 4 ms is one
  such pair; a stat alone serves the first row for the second bytes.
- The mtime that git checkout, git merge, git stash pop and git worktree add leave, in a
  throwaway repository under `local/scratch/a1/git` (identity from the four GIT_ variables of
  the run, GIT_CONFIG_GLOBAL and GIT_CONFIG_SYSTEM at /dev/null): each sets the mtime to the
  time it writes the file, inside the window of the command, not the time of the commit (the
  new file of worktree add had an mtime 0.68 s after the commit it holds). The stat changed
  across each of them, and in 40 trials of `git checkout main` then `git checkout b`, two
  commits of one size, 0 of 40 left a stat equal across different bytes (a checkout takes
  about 5 ms, longer than a tick). So git does not defeat a stat by itself; the two cases
  above do.

Rows, probed with a read(path) that hashes the bytes, selects the row of its path and decodes
it when the hash is its own, else parses and writes it (`path TEXT PRIMARY KEY, sha256, data`):

- A row per path, served only when the sha256 of the bytes read now is its own, so a row is true
  of the bytes it was hashed from whoever wrote the file: an edited file read as a miss, and
  the same bytes put back read as a miss too (the row held the edited ones); no row serves
  bytes it was not hashed from.
- Built by path: 371 rows in 622 ms and 1,759 rows in 2,726 ms (NORMAL, one transaction each,
  the parses included); every file read by path warm: 42 and 183 ms, all hits but the one
  whose row the removal probe had dropped.
- A file deleted leaves its row. Opening the index, WAL set, listing its rows against the
  listing of the folder and removing the rows of the files gone: 1.4 and 2.8 ms with none to
  remove, 6.0 and 14.4 ms with one removed, and the listing of the folder (`rglob`) costs
  3.7 and 7.2 ms that a command pays already (the draft saw 3.6 and 8.7 ms for 313 rows). A row
  of a deleted file never serves, since a read starts from a path that exists; the removal is
  for the size of the file.
- A file whose parse raises (no TOML): `id = = nope` raised `TOMLDecodeError` from the read, its
  message equal to that of `tomllib.loads` of the file, and left 0 rows, so the refusal of
  fgraph stays word for word and the file is read again at the next read.

The verdict, weighed on those times: the hash at every read. A pass costs 4.5 and 27.2 ms,
about 1.5 percent of a pass of parses; it is true whatever mtime a tool leaves (cp -p, rsync
-t, a second write within a tick) and takes no state of the file system. A stat alone is wrong
in the two probed cases, one of them (a write within 4 ms) common to a program that writes
twice. A stat then the hash, the hash made only when the stat changed, serves the same two
wrong rows as a stat alone; made always, it is the hash plus 1.0 and 6.2 ms. The cost of the
hash is not what decides the index: the times of Reads measured are.

### Reads that write

The reads of fgraph take no lock today (READS of `src/flowgraph/parser/locked.py`); a read that
fills the index writes.
Probed on 2026-12-01 with a throwaway `read(path)`: it reads the bytes, hashes them, selects the
row of the path and decodes it when the hash is its own, else parses and writes the row
(`INSERT OR REPLACE`); the connection opened at the first read by
`sqlite3.connect(<copy>/.cache/index.sqlite3, timeout=1.0, isolation_level=None)`, `journal_mode`
WAL, the folder `.cache/` made inside the copy with a `.gitignore` holding `*`; every error of
sqlite3 or of the file system caught and the read then gives the parse, and the store gives the
index up for its life. `uptime` load 2.3 to 2.8 (other lanes running suites).

- Four processes building the index from none at one time, on the 371 files of `record`: each
  took 1.11 to 1.13 s, each parsed (missed) 152, 164, 184 and 190 files and hit the rest, each
  read every file equal to `tomllib` (371 of 371), no error, exit 0 for all four, 371 rows in
  the end, and a read afterwards hit 371 of 371. WAL lets the four insert in turn, each insert
  waiting on the others for milliseconds; no read raised. The draft saw 1.0 s and 182 to 212 of
  313.
- A read while another process holds `BEGIN EXCLUSIVE` on the index: the selects go on (3 hits
  in 1.4 and 3.1 ms, in two runs); a miss parses, then its insert waits the timeout of 1.0 s and
  raises `sqlite3.OperationalError: database is locked`, and the read gives the parse. A store
  that goes on using the index waits the timeout again at each miss: 8 misses cost 6.04 s with
  5 of them waiting (the holder let go at 6 s, so the last three wrote). The store that gives
  the index up at the first error: 8 misses cost 1.02 s, 1 error, every read the parse. So the
  read waits once, raises nothing out of the store, and parses.
- A file an fgraph write replaces between the read of its bytes and the write of its row: with
  the order bytes, hash of those bytes, parse of those same bytes, row, the row holds the hash
  and the parse of v1 whatever the file is by then (probed: the file replaced right after the
  read of the bytes; the read gave v1, the row's hash was that of v1, its data v1, and the next
  read, of v2, missed and wrote v2). Any order keeps a row true to its hash so long as the parse
  is of the bytes hashed, never of a second read of the file: probed the wrong order (hash the
  bytes, read the file again for the parse), which left a row with the hash of v1 and the data
  of v2, untrue. So the read decodes `bytes`, never `path.read_text()` twice.
- An index file that is no database: `sqlite3.DatabaseError: file is not a database` at the
  first statement (the `PRAGMA`), every read gave the parse, and with no giving up each read
  raised again (2 errors for 2 reads). The index stays broken until the file is removed:
  removing it and making it anew gave a miss then a hit. So a `DatabaseError` removes the file
  once, and an `OSError` while removing it gives the index up.
- A record folder that cannot be written (`chmod 555` on the copy of `.fgraph/`): `mkdir` of
  `.cache/` raised `PermissionError: [Errno 13]`, the read gave the parse, and no `.cache/`
  folder was left. The index is then never made in a record the reader cannot write, and a
  read-only checkout reads as it does today.
- The `ResourceWarning` of Python 3.14.7 for a connection collected unclosed: with the
  connection held by the read and not closed, `python -W always` printed `ResourceWarning:
  unclosed database in <sqlite3.Connection object ...>` at the collection (and the same showed
  in the probe itself); with `weakref.finalize(read, connection.close)` at the open, no
  warning. An open and a close at each read cost 142.1 ms for 313 warm reads (0.45 ms each)
  against 40.5 ms with the connection kept (the draft: 0.39 ms, 120 ms). So one connection
  kept, closed by `weakref.finalize`.
- The journal and synchronous modes kept: WAL (the only mode in which the four processes and
  the selects while another holds the lock above go on) and `synchronous=NORMAL`, from the
  builds of Reads measured: one transaction per file cost 477 ms under NORMAL and 2,325 ms under
  FULL for 371 files (2,408 and 10,798 ms for 1,759). A power loss under NORMAL can lose the
  last rows, never corrupt the file, and a lost row is a miss. WAL makes two more files beside
  the index, `-wal` and `-shm`, which the `.gitignore` of `.cache/` covers.

### Where it lives

Each copy of the record keeps its own, `.fgraph/.cache/` in the worktree of a work item, built
anew at its first read there; or one for the repository under `git rev-parse --git-common-dir`,
its rows keyed by worktree and path. The records one command opens, counted by a spy on
`open_store` in a throwaway repository under `local/scratch/a1/wt` with the development on and
two started work items (`fgraph start --agent`, two worktrees under `proj.worktrees`), `uptime`
load 3.0:

| Command | run in | open_store calls | distinct records |
|---|---|---|---|
| status | main | 11 | 3 (main 1, each worktree 5) |
| status | each worktree | 11 | 3 (the same) |
| show of a work item | main | 12 | 3 |
| about of a work item | main | 16 | 3 |
| show or about | in a worktree | 2 | 2 |

The calls are those of `across_worktrees` and `find_task_ids`, `where_written` and `main_store`
(`grep -n 'open_store(' src/flowgraph/development/worktrees.py`): each started row opens the
store of its worktree five times in one status. An index per record opens one connection per
call at 0.22 ms best and 0.38 ms median (connect, WAL, synchronous, create if missing, close),
so 11 opens cost 2.4 to 4.2 ms, or one per distinct record if the store keeps its connection,
as above. Making the file in a record with none cost 24.9 ms best and 33.9 ms median per record,
so a status that meets 3 records new to it makes 3 files: about 75 to 100 ms, on top of the
build of each at its first read (477 ms for 371 files, NORMAL).

- One per copy (leading): a worktree removed takes its index with it (`git worktree remove` of
  a worktree holding one exited 0, the ignored file not counting as a change), a copy never
  holds rows of another copy, and one process owns the index of one record. The price: the
  first read in each new worktree is the build from none, 0.77 s on this record and 4.0 s on
  the synthetic one for status (Reads measured), against 1.36 s and 8.65 s for the command as
  it reads today, 0.54 s and 2.9 s for the record read once.
- One per repository under `git rev-parse --git-common-dir`: no build at the first read of a
  worktree (the rows of the paths of main are served by hash wherever the bytes are the same,
  most of them), and nothing for git to ignore, since `.git` is never listed; but rows keyed by
  worktree and path grow with each worktree and never go with it (nothing runs at a `git
  worktree remove` of fgraph's own, nor of a `git` one), and every worktree and every lane
  writes one file, which the four-process probe above shows survives, at the price of the
  timeouts of `BEGIN EXCLUSIVE` held by any of them.

How git ignores it, each run in a throwaway repository under `local/scratch/a1/ign` (identity
from the environment of the run):

- `.fgraph/.cache/.gitignore` holding `*`: `git status --porcelain --untracked-files=all`
  printed nothing; `git add -A .fgraph` staged nothing; `git check-ignore -v` named
  `.fgraph/.cache/.gitignore:1:*` for the index, for its `-wal` and for the `.gitignore` itself;
  `git worktree add` made no `.cache/` in the new worktree (it is not tracked, so a worktree
  builds its own); `git worktree remove` of a worktree holding one exited 0 with no
  `--force` (`remove_worktree` of `src/flowgraph/development/git.py` runs it with none);
  `uncommitted_files` of `src/flowgraph/development/uncommitted_git.py`, which lists the files
  git neither tracks nor ignores, printed `[]` in the checkout and in the worktree holding one.
- A line of the `.gitignore` of the repository (`.fgraph/.cache/`): status printed nothing,
  `check-ignore -v` named `.gitignore:1`, `uncommitted_files` printed `[]`. It is the user's
  file, which fgraph does not write today (it writes nothing of the repository outside
  `.fgraph/`), and a repository that never added the line shows the index.
- A `.fgraph/.gitignore` holding `.cache/`: status printed nothing, `check-ignore -v` named
  `.fgraph/.gitignore:1`, `uncommitted_files` printed `[]`, and the file, tracked, reaches each
  new worktree. But `init_record` of `src/flowgraph/record/init.py` writes `config.toml` alone
  today, and a record made before would hold none until something writes it.
- Nothing ignoring it (the case of a record that has no `.gitignore` of this kind and a reader
  that makes the folder): `git status` printed `?? .fgraph/.cache/index.sqlite3`, `-shm` and
  `-wal`, and `uncommitted_files` printed the same three files, so a started work item would
  show uncommitted files it never wrote. Hence the `.gitignore` made inside `.cache/` by the
  same read that makes the folder, the one of the first case, which needs no other file.

### Index answer

The bar is the Decision of 2026-11-30 on F-0034: the index is not wanted whatever the times; a
yes needs fgraph status, show and about faster with the index, warm, on both records, the
build from none said beside them. The hypothesis of Q-0005 names what they are faster than:
the record read once, each file parsed once. The seconds, from Reads measured (best of three,
load 1.6 to 4.3, other lanes running suites):

| Command, record / synthetic | as today | each file once | index warm | index from none |
|---|---|---|---|---|
| status | 1.363 / 8.646 | 0.544 / 2.925 | 0.392 / 2.343 | 0.765 / 3.983 |
| show S-0173 | 1.838 / 12.806 | 0.593 / 3.670 | 0.463 / 2.666 | 0.781 / 4.757 |
| about bucket | 3.898 / 27.450 | 1.062 / 6.877 | 1.036 / 7.051 | 1.690 / 9.370 |

Answer: NO to the hypothesis. Warm, the index is faster than the record read once on four of
the six cells (status and show on both records), ties on one (about, record: 1.036 against
1.062 s) and is slower on one (about, synthetic: 7.05 against 6.88 s, 7.33 against 6.57 s
interleaved at the same load). The bar asks the six, and it fails on the sixth: a command that
reads a file up to 16 times pays a select and a JSON decode at each of the 26,189 reads of about
on the synthetic record, more than the 1,758 parses the index spares. Where it wins it wins by
0.13 to 1.00 s, the saving of the one parse of each file, and it pays for that with the build
from none, 0.77 s and 3.98 s for status (0.22 and 1.06 s above the record read once), at the
first read after `.fgraph/.cache/` is deleted and in each new worktree, with a file, a
`.gitignore` and two more files (`-wal`, `-shm`) to keep in each copy of the record.

The reading that flips it, said plainly: against the command as it reads TODAY the index wins
on all six, 3.5 to 4.8 times (status 1.363 to 0.392 s and 8.646 to 2.343 s). But so does a
memo of the parse for the life of one command, 2.5 to 4.0 times, with no file, no folder, no
hash of the index, no invalidation and no lock: the repeated reads (4.5 parses a file in one
status, 16 in one about, after U-0018) are what costs, and they are cut by parsing each file
once in the command, not by a file kept on disk. If the developer reads the bar against today's
command, the answer is yes and the shape below is the one the evidence gives.

The points of the decision, on that evidence:

- Whether a read may write the index: yes if it is built; the reads take no lock, and a miss
  inserts under WAL with a timeout of 1.0 s. Four processes building at once all read every file
  equal to `tomllib`, exit 0 (Reads that write); a held `BEGIN EXCLUSIVE` costs one wait of 1.0 s
  and the parse, never an error out of a read, when the store gives the index up at the first
  error.
- Where the index lives for the worktree of a work item: in each copy of the record,
  `.fgraph/.cache/index.sqlite3`, built anew at its first read there (Where it lives). One per
  repository under the git common dir is not leading: rows by worktree never go with it.
- Rows per file (the parse of each file) or the edges alone: the parse of each file. The
  measures are of that; the edges were not measured here, and a row per file serves every
  command (status, show, about read the parse), while edges alone would still parse each file
  for its fields.
- How git ignores it: `.fgraph/.cache/.gitignore` holding `*`, made by the same read that makes
  the folder; probed to leave git status, git add, git worktree add and git worktree remove
  untouched, and `uncommitted_files` empty. A line of the repository `.gitignore` or a
  `.fgraph/.gitignore` of `fgraph init` is not needed, and a record made before has neither.
- The hash or the stat: the hash of the bytes at every read, 4.5 and 27.2 ms for a pass of
  every file; a stat alone misses a rewrite of the same size with the mtime put back and 88
  percent of two writes of one size within the 4 ms tick of ext4 (Invalidation).
- What S-0173, S-0174 and S-0175 build, if the answer were yes: `src/flowgraph/record/index.py`,
  a cache of what each TOML file of `items/` and `terms/` parses to, in
  `.fgraph/.cache/index.sqlite3` of each copy of the record; a row per path (`path`, `sha256`,
  `data` as JSON with `$datetime`, `$date` and `$time` tables), served only when the sha256 of
  the bytes read now is its own, else the file is parsed and its row written by the read
  itself, no lock of fgraph; any failure of the index gives the parse with no word and the
  store gives the index up, a `DatabaseError` removing the file once; one connection kept per
  record, closed by `weakref.finalize`, WAL and `synchronous=NORMAL`; the parse always of the
  bytes hashed, never of a second read of the file; the file adapters take the read as a
  `ReadToml` callable, so the Store and every view stay as they are. The points that differ
  from the drafted shape: the `.cache/.gitignore` is made by the read, not by `fgraph init`;
  the connection is kept and finalized, not opened at each read; the rows of a deleted file
  are removed when the index is opened (1.4 to 14 ms) and not by a command; the edges of S-0175
  are not supported by this Spike and need their own measure before they start.
- With the answer no: S-0173, S-0174 and S-0175 are to be removed (the coordinator halts for the
  developer's word; this Task removes nothing). What stays: cutting the repeated reads inside
  one command to one parse of each file, a memo kept for the life of the command, which this
  Spike measured at 2.5 to 4.0 times on both records and which needs a Story of its own if the
  developer wants it.

The one sentence the landing gives as `--decision`: No, a SQLite index of the parse of each file
is not built: warm it is 3.5 to 4.8 times faster than the command as it reads today but not
faster than the record read once (status 0.39 against 0.54 s, about 7.05 against 6.88 s on the
synthetic record, with a build from none of 0.77 s and 3.98 s for status), the repeated reads
(4.5 parses of a file in a status, 16 in an about) being what costs; S-0173, S-0174 and S-0175
are to be removed (docs/domain-model.md, Read index: Reads measured, Invalidation, Reads that
write, Where it lives, Index answer).

### Parsed once

U-0047 builds the memo that answer left open: a command parses each file of the record at most
once, the parse kept in memory for the life of one command run and nothing written to disk. It
narrows decision (4) of U-0018, which refused a memo of parsed files in the adapter and does not
bar one that lives for one command (the developer's decision of 2026-12-01).

- `src/flowgraph/record/parse_memo.py`: `Parse`, a named `Callable` of the text to its parse,
  and `make_memo()`, which makes a fresh one keeping each parse by the sha256 of its text, so a
  file a write changed is parsed anew with no invalidation. The module keeps no state of its own.
- The parse is passed down, never ambient: the readers of work item, Feature, term and queue
  files, and the detail and Task ids of a work item, take it as a parameter, `tomllib.loads` by
  default; `open_files(record, parse)` hands it to every one of them.
- `run` of `flowgraph.cli`, handed `open_files` itself (checked by identity), binds
  `partial(open_files, parse=make_memo())` once per call, so each call, one CLI process or one
  tool call of `fgraph mcp`, has a memo of its own, shared by every store that run opens (the
  checkout, the worktrees, `held_elsewhere`), and dropped when it returns. `OpenStore` keeps its
  signature, and any other `open_store`, as the fakes of the tests, is used as given.
- A parse handed out is never mutated by its readers: pydantic validates without changing its
  input, which `tests/record/test_parse_memo.py` states. `config.toml` is read once per run and
  is left out.
- `tests/functional/test_parse_once.py` counts the parses of `status`, `show` and `about` by the
  sha256 of the text: none above one.

Times, best of three of `uv run fgraph` (the start of uv included) on this record on
2026-12-01, load average about 1.2 (`uptime`):

| Command | Before (main) | After (U-0047) |
|---|---|---|
| status | 3.03 s | 1.97 s |
| show S-0122 | 3.82 s | 1.52 s |
| about backlog | 5.02 s | 2.25 s |

The record has grown since Q-0005 measured it (0.54, 0.59 and 1.06 s for the record read once,
without the start of uv), so the two series do not compare to the second.

## Writes at one time in two worktrees

Q-0003 asks whether two writes of fgraph made at one time in two worktrees of
one repository give two items one id, or leave copies of the record that
conflict at `fgraph sync` or at the landing. Its probes ran on 2026-12-01 in
throwaway git repositories, the identity of each commit from
GIT_AUTHOR_NAME, GIT_AUTHOR_EMAIL, GIT_COMMITTER_NAME and GIT_COMMITTER_EMAIL,
the development on, the fgraph of the worktree of Q-0003 at its tip. Known
before the probes: the next Task id is one above the highest in the record of
every worktree (Persistence), each write taking the lock of the copy it
writes (B-0035).

### Ids given at one time

What was run. A record with two Stories, S-0001 and S-0002, each with one
Task, both started, so each has its worktree. One round is `fgraph add task
"rN one" --parent S-0001 --output o --check true` run in the worktree of
S-0001 and `fgraph add task "rN two" --parent S-0002 ...` run in the worktree
of S-0002, both started as two processes at one time (`subprocess.Popen` of
both, then wait). The second probe is `fgraph add story` on `main` beside
`fgraph add task --parent S-0001` in the worktree of S-0001, 10 rounds, on a
record of its own.

| Probe | Rounds | Both exit 0 | One id twice | Task lost | Non-add lines |
|---|---|---|---|---|---|
| add task in two worktrees | 20 | 20 | 12 | 0 | 0 |
| add story on main, add task in a worktree | 10 | 10 | 0 | 0 | 0 |

The rounds of the first probe that gave one id twice: 3, 4, 6, 7, 8, 9, 11,
13, 14, 15, 19 and 20. The ids of each round, worktree of S-0001 then
worktree of S-0002, as printed:

```text
round  1: added T-0003 to S-0001 | added T-0004 to S-0002
round  2: added T-0005 to S-0001 | added T-0006 to S-0002
round  3: added T-0007 to S-0001 | added T-0007 to S-0002
round  4: added T-0008 to S-0001 | added T-0008 to S-0002
round  5: added T-0009 to S-0001 | added T-0010 to S-0002
round  6: added T-0011 to S-0001 | added T-0011 to S-0002
round  7: added T-0012 to S-0001 | added T-0012 to S-0002
round  8: added T-0013 to S-0001 | added T-0013 to S-0002
round  9: added T-0014 to S-0001 | added T-0014 to S-0002
round 10: added T-0015 to S-0001 | added T-0016 to S-0002
round 11: added T-0017 to S-0001 | added T-0017 to S-0002
round 12: added T-0018 to S-0001 | added T-0019 to S-0002
round 13: added T-0020 to S-0001 | added T-0020 to S-0002
round 14: added T-0021 to S-0001 | added T-0021 to S-0002
round 15: added T-0022 to S-0001 | added T-0022 to S-0002
round 16: added T-0023 to S-0001 | added T-0024 to S-0002
round 17: added T-0025 to S-0001 | added T-0026 to S-0002
round 18: added T-0027 to S-0001 | added T-0028 to S-0002
round 19: added T-0029 to S-0001 | added T-0029 to S-0002
round 20: added T-0030 to S-0001 | added T-0030 to S-0002
```

The second probe gave S-0003 to S-0012 on `main` and T-0003 to T-0012 in the
worktree, one id each, none twice.

On the last state of the first probe, `fgraph status` on `main` printed
`S-0002  0/21 T  [a]  story 2` and `S-0001  0/21 T  [a]  story 1`; `fgraph
show S-0001` in its worktree and `fgraph show S-0002` in its own each printed
`Tasks (21)`, each Task once in its own file, the seed Task and the 20 of the
rounds. Twelve ids are in both files (T-0007, T-0008, T-0011, T-0012, T-0013,
T-0014, T-0017, T-0020, T-0021, T-0022, T-0029, T-0030), each for a different
Task.

`fgraph sync`, run in each worktree after the 20 rounds, printed:

```text
merged main into wi/S-0001-story-1 at 8784dd3
wi/S-0002-story-2 holds main already at bfe650f
```

both exit 0. No line fgraph printed in either probe was other than an
`added ...` line or the two `fgraph sync` lines above.

### Merges of the record

What was run. For each pair a fresh throwaway repository with the development
on and Story S-0001 started, one guard Task T-0001 in it, so it has its
worktree; the write of the worktree, the write of `main`, then `fgraph sync`
in the worktree; and on a second copy of the same pair, the Tasks of S-0001
completed in its worktree, then `fgraph land S-0001 --message ...` on `main`
with no sync before it. `git status --short` of `main` printed nothing before
each landing, so none was refused for a dirty checkout. A write that fgraph
refused is a row of its own below the table, with the line as printed.

| Pair, worktree write / main write | `fgraph sync` | `fgraph land` | Files in conflict |
|---|---|---|---|
| a: start and complete T-0001 / `add story` | merged | landed | none |
| b: start and complete T-0001 / `reorder S-0003 --before S-0002` | merged | landed | none |
| c: start and complete T-0001 / `note S-0002 --finding` | merged | landed | none |
| d: `add task` to S-0001 / `add task` to Backlog S-0002 | merged | landed | none |
| e: `amend S-0001 --description --deviation` / `add term`, `note F-0001 --finding` | merged | landed | none |
| f: `note S-0001 --decision` / `land S-0002` | merged | landed | none |
| g: complete T-0001, then `note S-0001 --finding` / S-0001 completed by hand | exit 2, conflict | exit 2, merge failed | `.fgraph/items/S-0001.toml` |
| h1: start and complete T-0001 / `start S-0002` (Backlog, one Task) | merged | landed | none |
| h2: `add task` to S-0001 / `remove S-0002` | merged | landed | none |
| h3: `add task` to S-0001 / `note S-0001`, `amend S-0001` | merged | landed | none (both main writes refused) |
| h5: `config set` / `config set development.merge squash` | merged | landed | none (the worktree write refused) |

Every row but g exited 0 at `fgraph sync` and at `fgraph land`; the lines were
`merged main into wi/S-0001-story-1 at <sha>` (or `holds main already at
<sha>` where `main` had written nothing the branch lacked) and `landed S-0001
at <sha>`, then `run: w -> t`. Pair f landed S-0002 on `main` first, so its
sync merged the files of two work items and its landing came after the
landing of the other, in both copies without a conflict.

Pair g. The work item completed on `main` by hand while its branch lives: on
`main`, `fgraph complete S-0001` printed `fgraph: error: S-0001 is completed
with --commit: the development is on, development.enabled = true`, and with
`--commit` of the head of `main`, `fgraph: error: S-0001 has Tasks to complete
first: T-0001` (its Task is complete on the branch alone). So the probe
merged the branch into `main` with `git merge --no-ff wi/S-0001-story-1 -m
"chore: merge the branch by hand"`, then `fgraph complete S-0001 --commit
<head of main>` printed `completed S-0001 at a883c44`; then, in the worktree,
`fgraph note S-0001 --finding "found in wt after"` printed `noted S-0001`. The
two lines of the conflict, as printed:

```text
$ [wt1] fgraph sync
fgraph: error: main does not merge into wi/S-0001-story-1: conflict in .fgraph/items/S-0001.toml -- nothing is merged, the branch is as it was
exit 2
$ [main] fgraph land S-0001 --message feat: land S-0001
fgraph: error: git merge --no-ff --no-commit --quiet wi/S-0001-story-1 failed: 
exit 2
```

after each, `git status --short` of the checkout of `main` and of the worktree
printed nothing, and `main` held no MERGE_HEAD. The line of the landing ends in
`failed: ` with no reason after it, and names no file.

Writes fgraph refused, the line as printed:

```text
$ [main] fgraph add term t1 --means a term
fgraph: error: 't1' reads as the id T-0001: a term name is no id
$ [main] fgraph note S-0001 --finding found on main about the started item
fgraph: error: S-0001 is started: its Tasks are written in its worktree, <the worktree of S-0001>
$ [main] fgraph amend S-0001 --description amended on main
fgraph: error: S-0001 is started: amend it with --deviation TEXT, what changes in what it was agreed to do
$ [wt1] fgraph config set development.merge squash
fgraph: error: the configuration is not set here: the branch wi/S-0001-story-1 writes S-0001 alone
$ [main] fgraph config set development.merge rebase
fgraph: error: development.merge is "rebase": it takes merge-commit, squash, fast-forward or pull-request
$ [main] fgraph start S-0002 --agent a
fgraph: error: S-0002 has no Task to start with
```

The first was run again with `probe-term` as the term and printed `added
probe-term`; the last with a Task added to S-0002 and printed `started S-0002`
and `branch wi/S-0002-backlog-2 in <path>`.

Pair h7, two worktrees. S-0001 and S-0002 each started with one guard Task;
`fgraph add task` in the two worktrees started at one time (round 1 gave the
one id twice in both copies): `added T-0003 to S-0001` and `added T-0003 to
S-0002`. The Tasks of both completed in their worktrees, `fgraph land S-0002`
then `fgraph land S-0001` on `main`, in one copy with `fgraph sync` in the
worktree of S-0001 between, in the other with none. All exit 0: `landed
S-0002 at <sha>`, `landed S-0001 at <sha>`, each `run: w -> t`, and the sync
printed `merged main into wi/S-0001-story-1 at 3337e94`. On `main` after, in
both copies, `fgraph status` printed `completed (2)` and `fgraph show
S-0001` listed `T-0001  task 1` and `T-0003  r1 one`, `fgraph show S-0002`
listed `T-0002  task 2` and `T-0003  r1 two`: two Tasks of one id on `main`,
each in the file of its own work item, no line printed about it. `fgraph show
T-0003` printed `fgraph: error: 'T-0003' is no Story, Upkeep, Bug, Spike or
Feature id nor the name of a term`, exit 2, as it prints for any Task id.

The pairs a, b, c, d, e, f, h1 and h2 are held by
`tests/functional/test_record_merges.py` (U-0048), each merging at `fgraph
sync` and landing at `fgraph land`, exit 0, so criterion 3 of F-0026 cannot
regress; the one conflict, pair g, is B-0065.

### Answer of Q-0003

Yes: two `fgraph add task` made at one time in two worktrees gave two Tasks
one id in 12 of 20 rounds, and landed so on `main`; no pair of writes made
with fgraph alone left copies of the record that conflict at `fgraph sync` or
at the landing.

1. Ids -- one Bug to file under F-0026 (the Feature that holds the Stories of
   the Ids and of the Merges, F-0027 being merged into it on 2026-11-30).
   Observed: `fgraph add task` run at one time in the worktrees of two
   started Stories, 20 rounds, printed `added T-0007 to S-0001` and `added
   T-0007 to S-0002` in 12 rounds, exit 0 both, no other line; after a landing
   of both Stories `main` holds two Tasks `T-0003` in two files, and no
   command printed a line about it. Expected: each Task an id of its own, or
   one add refused in one line, as the Persistence part says (the next Task
   id is one above the highest in the record of every worktree). `fgraph sync` and
   `fgraph land` printed `merged` and `landed` for the two Stories that hold
   the one id; the Bug names that too. None seen in 10 rounds of `fgraph add story` on `main` at one time with `fgraph add
   task` in a worktree: no id twice.
2. Merges -- none to file under F-0026 for a pair made with fgraph alone: of
   the pairs a to h5 only g conflicted, and g is the one the domain model
   names, a work item completed on `main` by hand while its branch lives; to
   make it the probe merged the branch into `main` with git, since `fgraph
   complete S-0001` on `main` was refused. One Bug for what g printed: the
   landing says `fgraph: error: git merge --no-ff --no-commit --quiet
   wi/S-0001-story-1 failed: ` with no reason and no file, where `fgraph sync`
   says `conflict in .fgraph/items/S-0001.toml`. Observed: the line of the
   landing ends in `failed: `; expected: `fgraph land` names the files in
   conflict as `fgraph sync` does. The file in conflict is
   `.fgraph/items/S-0001.toml` in both.
3. The Stories, the decision being the developer's. S-0166 (Ids) stands as
   written, reworded to the pair seen: its Given, When and Then name two
   started work items and `fgraph add task` at one time, which is the pair
   that gave one id twice; its Tasks hold a racing store in
   tests/functional/test_writes_at_one_time.py, and the probe here ran two
   real processes, the same pair. S-0167 (Merges) as written -- `fgraph sync`
   then `fgraph land` merge with no conflict in a file of the record -- is
   already true for every pair of writes probed but g: it is proposed for
   removal with its criterion 3 as met by Q-0003, or reworded to the one line
   of the landing in 2, the developer deciding. S-0168 and S-0169 were not
   probed here and stand as written.
4. Not probed: more than two worktrees; two worktrees writing at one time
   anything but `add task`, two `fgraph note` of one work item, two starts at
   one time (a test holds them, tests/functional/test_starts_at_one_time.py);
   two writes at one time on `main` alone; a write made with the checkout of
   `main` dirty; `fgraph land` with a gate set; two clones of one repository;
   a remote; the Tasks of a work item completed by hand while its branch
   lives, other than through git merge; and the files of two Stories that a
   landing merges when both Tasks name one file (S-0168).

## Evidence

A completed item carries the proof that it is completed. For a work item,
under a Feature or standing alone, that is the commit on `main` that holds it.
For a Feature it is the evidence of the completion of its last work item.

The commit is the evidence of the development, the reading decided when
S-0041 was ordered, a commit optional always shown and not taken: it names
the work beside the record that the item is completed with. With the
development off there is no such work, so an item is completed without a
commit, a Task as a work item.

| Type | With the development on | With it off |
|---|---|---|
| `Story`, `Bug`, `Upkeep`, `Spike` | the commit on `main` | none, or the commit given |
| `Task` | its commit | none, or the commit given |
| `Feature` | the commit of its last work item | none, or the commit given for that work item |

- `fgraph complete` needs `--commit` with the development on, of a Task as of
  a work item: without it, it exits 2 naming `--commit` and the key,
  `development.enabled`, and nothing is saved.
- With the development on and the record inside a git work tree, a record git
  ignores included, the commit given is asked of git as
  `git rev-parse --verify <sha>^{commit}`: a sha, whole or abbreviated, that
  names one commit of the repository is held, on `main`, on another branch or
  on none. A sha git does not know, the sha of an object that is no commit, as
  a tree, and an abbreviation several commits share exit 2 with the line
  `fgraph: error: T-0001 cannot complete: the repository holds no commit c6e0f15`,
  nothing is saved and no check of the Task is run. A Task is refused as a work
  item is; `fgraph land` writes its own merge commit and is not asked. The
  check is `src/flowgraph/development/commit_held.py`.
- With the development on and the record inside a git work tree, a record git
  ignores included, the commit given to `fgraph complete` of a started Task is
  read (the files that one commit changed, a merge by what it brought to its
  first parent) and each file is held to the brief of the Task, its title, its
  expected output and its description (S-0142, the scope rule 1 of board 1). A
  file is named when a word of those texts, cleaned of the punctuation around it
  and of a line number or a test name after a colon, is its path from the top of
  the repository, or is a directory of two segments or more above it written with a trailing slash, so
  `src/a.py:12` and `src/a.py::test_x` name `src/a.py`, as `fgraph brief` reads a
  governed path (the decision of 2026-11-24 on S-0142, and of 2026-11-30 on U-0029 for the
  whole rule, title included). A bare file name names a
  file at the top alone, a pattern is not read, the check of the Task is not
  part of the brief. Each text is read up to the words `Out of bounds:` alone (the decision of
  2026-11-30 on B-0053), so a file or a directory a Task puts out of bounds after them names no
  file; `check_files_named`, `commit_task` and `not_named_of` read it the same.
  The words `Read only:` end a text the same way, for a file a Task cites and does not
  change: a start beside a work item that changes it is not refused, and a commit that
  changes it is (B-0195). The files under
  the directory of the record are never asked, since
  `fgraph` commits its own writes there. A file the commit renamed is read by both its paths
  (`changed_files` and `changed_files_of` give `--no-renames`, B-0222), so a rename whose old path
  the brief does not name is refused. A file not named exits 2 with the line
  below, each such file listed, nothing saved and the check of the Task not run:
  `fgraph: error: T-0001 cannot complete: the commit 3e9ae5c changed what its brief does not name: docs/notes.md`.
  One commit is measured, so work made in several commits is held to its brief
  by the one given. A work item completed by hand, `fgraph land`, the
  development off and a record outside a git work tree are not asked. A Task
  takes an amend of its description with a deviation, so the way out is also
  a description that names the file, a commit of the named files alone, or a
  Task of its own for the other file. The check is `check_files_named` of
  `src/flowgraph/development/named_files.py`, run after the commit is known to
  git and before the check of the Task.
- With the development off `fgraph complete` takes none, and a `--commit`
  given is still kept as the evidence. The commit given is not looked up, and a
  record outside a git work tree is not asked either, so a record whose shas
  come from elsewhere completes.
- The evidence is a value of its own in the model, a commit or none (`Commit`
  or `NoCommit`, `src/flowgraph/criterion/model.py`): no commit is a value of the
  evidence, not a missing one, as standing alone is a value of `parent`.
- A Spike is completed with its decision either way: the decision answers its
  hypothesis and stands beside the commit or none, and beside the answer, yes
  or no. A no is a completion as a yes is: nothing is refused for it and no Bug
  is filed.
- `fgraph land` is part of the development and completes the work item at
  the commit the landing leaves `main` on -- its merge commit, its squash
  commit or the tip of the branch, by `[development] merge` -- so a landed
  work item always carries its commit.
- `fgraph complete` says what it completed and, when there is a commit, where:
  `completed S-0001 at 677f9b0`, or `completed S-0001` alone. A Feature
  completed with it is named on a line of its own after it, at the same
  commit: `completed F-0001 at 677f9b0`, or `completed F-0001` alone.
- A Feature takes no `--commit` of its own: it holds the evidence of the work
  item that completed it, the same value, a commit or none (Persistence).

## Rules

- Every item is completed through `fgraph`. flowgraph is a framework: it
  wraps git step by step, starting with the start of a work item
  (Persistence).
- A Feature never holds a Task.
- A Task has exactly one parent among `Story`, `Bug`, `Spike` and `Upkeep`.
  It never stands alone and never shows at the level of the work items.
- A `Story`, `Bug`, `Spike` or `Upkeep` cannot start without at least one
  written Task.
- One work item holds at most one started Task; a blocked Task does not
  count. Agreed by the developer on 2026-11-21. A second Task is started once
  the first is completed or blocked; an unblock makes a Task started, so it
  is refused the same way beside a started Task. The refusal names the
  started Task, and a file that holds two started Tasks is refused when it is
  read, since no move reaches it. The Tasks of a started or a blocked work
  item are a `StartedTasks` (`src/flowgraph/task/list.py`), built by
  `make_started_tasks` alone, which refuses none and two started
  where the state is built (U-0037), so no type builds what the start and the
  moves refuse. `dataclasses.replace` is not checked by pyright, so a move
  that replaces the Tasks or the criterion of a work item keeps its own
  refusal.
- With the development on, a work item is completed only once it is on
  `main`, and names its commit there. With it off no commit proves it
  (Evidence).
- With the development on, `complete` asks that the repository holds the commit
  it is given (Evidence), and still does not ask that `main` holds it.
- With the development on, a Task is completed only at a commit whose files its
  brief names (Evidence).

## Ids

An id is the prefix of its kind and a number counted from 1 per kind, written
with at least four digits. `fgraph` hands out the next free number.

A command reads an id in any case, its dash and its leading zeros left out:
`f15`, `f-15`, `F15` and `f-0015` all name `F-0015`, once, as the arguments are
read. `fgraph` writes and prints the canonical form, and reads the files of the
record in it alone. A number of 0 is no id, so `f-0` is refused as before, and a
text that is no such spelling is left as typed.

`E-nnn`, `W-nnn` and `T-nnn` of board 1 are no ids of fgraph, see From board 1,
Archive.

| Kind | Id |
|---|---|
| `Feature` | `F-0001` |
| `Story` | `S-0001` |
| `Bug` | `B-0001` |
| `Spike` | `Q-0001` |
| `Upkeep` | `U-0001` |
| `Risk` | `R-0001` |
| `Task` | `T-0001`, unique across the record and the worktrees of its repository |

The `Q` of a Spike stands for question: a Spike is a question to answer. It
is the developer's choice of 2026-11-21, among the letters shown for a prefix
of one letter; until then a Spike was written `SP-0001`. `fgraph` reads `Q`
alone.

The `S` of a Story follows from that choice: `Q` for the Spike left `S` to
the Story, so the id of every kind has a prefix of one letter; until then a
Story was written `ST-0001`. The Stories of the record of flowgraph were
renamed with their numbers kept, `ST-0036` to `S-0036`, by hand, since no
command renames an id. The commits made before keep `ST` in their messages,
since history is not rewritten, and map to the new ids by the number.
`fgraph` reads `S` alone.

## Persistence

The record is plain TOML files tracked by git: git is its history, its backup
and its merge tool.

- `fgraph init` makes the record of a directory: with the key `git config
  fgraph.record` set and no `--dir`, the folder the key names, refused when that
  folder is there or when its parent is no directory; else `.fgraph/` in the
  directory it runs in. With `--dir PATH` init makes the record at the path, as every
  other command reads `--dir` (B-0045, the Decision of 2026-11-30: one meaning, where
  init read it as the directory to make `.fgraph/` in before); refused when the path
  is a directory already or its parent is no directory. A named folder is
  committed or not by the rule of any record. Inside it writes `config.toml` alone,
  at the defaults (`[git] commit = true`, `[development] enabled = false`),
  since git commits no empty directory; `items/` comes with the first write. In
  a git work tree it commits that file as one write of the record, `fgraph: make
  the record`, unless git ignores the record. There it also adds `/local/`, the folder
  beside the record that holds the inbox and the snapshot, to the one `.gitignore` at the
  root of the repository, unless the rules the repository shares ignore it already (a global
  ignore file and `.git/info/exclude` do not count); committed in the same commit, typed
  `chore`, when that file held no change not committed and git tracks it, else left
  uncommitted and warned of. A directory that holds `.fgraph/`
  or `fgraph/` is refused, exit 2, naming it, and nothing is written; init is
  the one command that runs with no record located.
- S-0128, the decision of the developer of 2026-11-23 (a key of the git
  configuration of the clone, no variable of the environment and no file at the
  root): the record is located in this order: `--dir`, then the folder the key
  `git config fgraph.record` names, relative to the root of the repository, then
  `.fgraph/`, then `fgraph/` in the directory it runs in. The developer writes
  the key; fgraph never does. No key, an empty value and a directory outside a
  git work tree read nothing, so a record outside git is located as before. A
  key that names no directory exits 2 with `fgraph: error: git config
  fgraph.record names <path>, which is no directory -- run fgraph init, or name
  another with git config fgraph.record PATH`. A `--dir` that holds no record
  -- no `config.toml` and no `items` directory -- exits 2 with `fgraph: error:
  --dir <path> holds no record: no config.toml and no items in it`, and ends
  with `; its record is DIR/.fgraph` when the folder given holds the record
  folder `.fgraph`, run before
  the configuration is loaded, so nothing is read or written; a record found by
  name or by the key is not asked; init alone runs with a directory that holds
  none; the Bug B-0054. Worktrees share the
  configuration of their clone and each reads the folder under its own top, so a
  tracked record is the directory at the same path inside each worktree, as the
  bullets on the Task ids and on status already say, while a folder git ignores
  is in the checkout of main alone and the same command in the worktree of a
  work item exits 2 naming the key and the path there. fgraph asks git whether a
  rule names the folder, as for `.fgraph/`, so a record meant to stay untracked
  is named in `.git/info/exclude` or a `.gitignore` and takes the rules of the
  bullets starting A record git ignores and With the development on, the start
  of a work item on an ignored record, both left as written.
- One directory, `items/`, holds every item: one file per work item with its
  Tasks inside it, named by its id, `items/S-0001.toml`. The prefix of the id
  is the one place that says the kind, so there is no directory per kind.
- The file holds a `state` line naming the type it loads into and only the
  fields that state needs. The path follows from the id alone, so a file
  never moves.
- A Task is one `[[tasks]]` table inside the file of its work item, in the
  order written, with its own `state` line. Its parent is the file that holds
  it, so no `parent` field is stored. A guard Task holds `guard = true`, written
  only for a guard, so a file written before reads its check as `RedFirst`.
- The next Task id is one above the highest in the record of every worktree
  of the repository, the developer's decision of 2026-11-21: `main` and the
  worktree of a started work item hand out no id twice. The record of another
  worktree is the directory at the same path inside it; its files are read as
  they are, committed or not. It covers the worktrees of one repository, not
  two clones, and a record outside a git work tree counts its own files.
- A started item is kept as `state = "started"` with its `started` time,
  beside the fields it had in Backlog. Only a started Story's file may hold a
  started Task; it is read back through the moves that start them, so a file
  holds no state those moves could not reach.
- A line of knowledge is one `[[knowledge]]` table inside the file of its work
  item, in the order noted, with its `kind`, its `text` and its `noted` time. A
  file without the table keeps none, and the table is read back whole in every
  state. `fgraph note` writes it as one write and one commit, `fgraph: note
  S-0001 in the record`, and says `noted S-0001`. With the development on, a
  started work item is noted in its worktree, where its Tasks are written, and
  every other one on `main`. `fgraph note` takes exactly one of `--finding`,
  `--decision`, `--deviation` and `--progress`, and the `kind` of the table is
  `finding`, `decision` or `deviation`; a file with any other kind is refused
  when read, naming the file. The id of a Task with one of the three kinds of
  knowledge, an id the record does not hold, a blank text and none or more than
  one of the four are refused, exit 2, nothing written. The table holds the key
  `mark`, `standing` or `open`, only when the line has one, so a file without
  it, as every file written before, is read as no mark, and a file with another
  word is refused when read, naming the file. `fgraph note` takes `--mark standing`
  or `--mark open` beside its kind, another word refused as `'done' is no mark:
  standing or open`, exit 2, nothing written. `fgraph show` lists the
  lines under `Knowledge (n)` after the Tasks, each with its kind, its date and
  its text, and no heading when there is none; the mark follows the text as
  `(standing)` or `(open)`, as in the line
  `  finding  2026-11-22 UTC  is the queue one file too  (open)`. A knowledge line
  is placed on a side when it is noted, with `fgraph note ID --finding TEXT --side
  project` or `--side process` (Q-0022#2): the table holds the key `side`, written
  only when given, so a file without it reads as no side, and a file with another
  word is refused when read, naming the file; the views end the line with
  `(side project)` right after its mark, and with nothing for a line with no
  side, never guessed, and every JSON line holds `side`, the word or null, among its
  ten keys; another word exits 2 by the choices of the option, nothing written.
  A line noted with none is placed later, once, with
  `fgraph place REF --side project` or `--side process` (S-0313): the key `side` is
  written into the table of that line, the one exception to a line never being
  amended, and its text, ref, kind and mark stay as noted; it takes a line of a
  Feature, of a work item in any state and one a later line supersedes, and three
  refusals exit 2 with nothing written: a line that holds a side, `S-0001#2 holds the
  side process already: a side is set once`; a ref the record lacks, `S-0001#9 is no
  knowledge line of the record: fgraph knowledge lists each line with its ref`; and
  another word than a side, by the choices of the option. The later line of
  a supersede holds the key `supersedes`, the list of the refs it names, only
  when it names some; `fgraph note` takes `--supersedes REF` once per line. The
  file written is that of the item the later line is noted on, saved whole as
  every note saves it, the table of the earlier line as it was, and the file of
  another item it names is not written at all, so the scope of a branch holds:
  a started work item notes it in its worktree and every other on `main`,
  whichever item holds the line superseded. The ref is checked at the note
  against the lines of the record where the note is written, read in any
  spelling of the id (`s1#2` is `S-0001#2`), and refused, exit 2 and nothing
  written, with `--supersedes names S-0001#9, which is no knowledge line of the
  record: fgraph knowledge lists each line with its ref`. A line may be
  superseded by several lines, and a superseded line may be superseded again.
  The other side is derived: `fgraph show` ends the superseded line, after its
  mark, terms and files, with `(superseded by S-0001#2)`, every superseding line
  named, read from the whole record, the started work items where `fgraph
  status` reads them.
- A progress line is one `[[progress]]` table inside the file of its work item,
  in the order noted, apart from `[[knowledge]]`, with its `text`, its `noted`
  time and, for a line of a Task, `task = "T-0001"`; a file without the table
  keeps none. `fgraph note S-0001 --progress TEXT` writes it as one write and
  one commit, `fgraph: note S-0001 in the record`, and says `noted S-0001`; of a
  Task, `fgraph note T-0001 --progress TEXT` says `noted T-0001 of S-0001` and
  commits `fgraph: note T-0001 of S-0001 in the record`. With the development on,
  a started work item that has a worktree is noted there, its Tasks too, or from
  `main` with `--dir` on the record of that worktree; `main` refuses it with
  `S-0001 is started: its Tasks are written in its worktree, <path>`, and every
  other work item is noted on `main`. Refused, exit 2 and nothing written: a
  Feature (`F-0001 keeps no progress line: fgraph note --progress takes a work
  item or a Task of it`), `--about` or `--governs` (`a progress line takes no
  --about and no --governs: it is no knowledge line`), `--mark`
  (`a progress line takes no --mark: it is no knowledge line`: a mark is for
  a knowledge line, and a progress line keeps none), `--side`
  (`a progress line takes no --side: it is no knowledge line`: a progress line
  is placed on no side), `--supersedes`
  (`a progress line takes no --supersedes: it is no knowledge line`: a progress
  line supersedes no line and none supersedes it, B-0037), a blank text (`text is
  empty`) and an id the record does not hold (`no Task T-0009 in the record`,
  `no Story S-0009 in the record`). `fgraph show` lists the lines of a Task under
  it as `progress`, with the day and the text, and those of the work item under
  `Progress (n)` after `Knowledge (n)`, with no heading when there is none.
- The answer of a closing is one `[verified]` table inside the file of a
  completed work item, with its `answer` (`yes` or `no`), its `text` and its
  `on` time, held only once there is one: a file without it, as every file
  written before, is read as before, and a Spike's file holding it is refused
  when read.
  `fgraph verify ID --yes TEXT` writes it as one write and one commit,
  `fgraph: verify S-0001 in the record`, and says `verified S-0001`, on `main`
  as a note of a completed item is. With `--no TEXT` it writes the answer no and
  files a Bug in the same write, as Amends states: `verify_item_no` of
  `src/flowgraph/command/verify.py` saves the work item first, alone, and returns
  `ClosingAnsweredNo`, and `reacted` adds the Bug after it, a failure putting
  every file back and raised (U-0039). It is refused, exit 2 and
  nothing written, for an item not completed, a Spike, a Feature, a Task, an id
  the record does not hold, a blank text, a second answer and a call with
  neither or both of `--yes` and `--no`.
  `fgraph show` lists it as `verified`, the answer, the day and the text, after
  the commit.
- The file of a work item holds the key `complexity` (`low`, `medium` or
  `high`) only when it has one: a file without it, as every file written
  before, is read as none, and a file holding any other word is refused when
  read, naming the file. `fgraph show` lists it as `complexity`, after the terms
  the item is about, only when there is one.
- `fgraph start S-0001 --agent sonnet-a1` names the agent a started work item is
  handed to, the reading of S-0113: one opaque word of at most 32 letters, digits
  and `. _ : / -`, built by `make_agent`, which fgraph does not interpret. The
  started work item holds it and the completed one keeps it; its file holds the
  key `agent` only when there is one, so a file without it, as every file written
  before, is read as none, and a file holding a name that is no agent is refused
  when read, naming the file. `fgraph show` lists it as `agent`, before the
  commit, only when there is one, and `fgraph status` lists it as `[agent]`
  between the progress and the title. `fgraph start F-0001 --agent sonnet-a1`
  hands the agent to the first work item the Feature starts. The start is refused,
  exit 2 and nothing written, for a Task, for a name that is no agent and with
  the development off, naming `development.enabled`. The start a completion, a
  landing or an unblock makes names no agent, and `fgraph start` of a work item
  started already stays refused, naming the agent that holds it, with the words
  `S-0001 is started already: sonnet-a1 holds it`; one no agent holds is refused
  as before with `S-0001 is started already`. Two starts at one time are made
  one after the other by the lock of the record (B-0035, B-0036), so one holds
  the work item. A started work item is handed to another agent
  by `fgraph hand`, below. The output line `started S-0001` is as before.
- `fgraph hand S-0001 --agent opus-b2` hands a started work item of any kind to
  the agent named, in place of the one it held or of none, the reading of S-0126:
  `--agent` is required, a command of its own, not a second `fgraph start`. It
  says `handed S-0001 to opus-b2` and commits `fgraph: hand S-0001 to opus-b2 in
  the record`. With the development on it is written where the Tasks of the work
  item are written: in its worktree, or from `main` with `--dir` on the record of
  that worktree; run on `main` without it, the scope of `main` refuses it and
  names the worktree. With no worktree, or a record outside git, it is written in
  the record itself. It is refused, exit 2 and nothing written, for a work item
  in Backlog, completed or removed, a Task id, a Feature id, a name that is no
  agent and with the development off, naming `development.enabled`. The agent is
  replaced and no history of the agents before it is kept in the file: the commits
  of the hands hold it.
- The file of a Feature holds its lines of knowledge as a work item's does, the
  same `[[knowledge]]` tables, read back whole in every state. `fgraph note` of a
  Feature is one write and one commit, `fgraph: note F-0001 in the record`, and
  says `noted F-0001`; `fgraph show` lists the lines under `Knowledge (n)` after
  its work items. It is written on `main` alone: on the branch of a work item,
  which writes that work item alone, the note of a Feature is refused naming it,
  as the write of any other item is, exit 2 and nothing written. A Task takes a
  progress line alone. A line of a Feature supersedes and is superseded the same
  way, named as `F-0001#1`.
- `fgraph knowledge` is a view of the whole record: it reads every work item and
  every Feature and writes nothing. It lists every line of each, with its date,
  its kind, its ref in place of the id of its item, as `S-0001#2`, and its text,
  then its mark when it has one, its terms as `(about gate)` and the files it
  governs as `(governs src/gate.py)`: each line ends with the files it governs,
  as `fgraph show` ends it (S-0081), the
  last noted first; lines noted
  at one time come in the reverse of the order they were collected, the work
  items by kind and id before the Features. The decision of a completed Spike is
  listed among the decisions at the time the Spike was completed, under the id of
  the Spike: it has no ref and cannot be named by `--supersedes`; it is not
  copied, and stays kept on the Spike as its `decision`. `--kind` narrows the list to
  `finding`, `decision` or `deviation`; any other word is refused naming the
  three, exit 2. A record with no line of the kind asked, or none, prints one
  line saying so and exits 0. `fgraph knowledge --search TEXT` narrows the list
  to the lines whose text holds the text, whatever the case of either; `--kind`,
  `--about` and `--search` narrow the same list, a line listed when it meets each
  one given. Only the text of a line is searched, not the title or the id of its
  item, its kind or its terms; with no such line it prints one line and exits 0
  (`no knowledge lines holding 'zzz' in the record`, or with a kind or a term asked
  too, `no decision lines about gate holding 'zzz' in the record`); a blank text is
  refused, exit 2, `search is empty`. The search is one filter of the entries,
  holding of `src/flowgraph/across/knowledge_list.py`, applied before the list is narrowed
  and ordered (S-0146).
  `fgraph knowledge --live` lists the live lines alone, the last noted first, each as
  the list writes it, with its ref and its mark; the default stays every line. What is
  superseded is read over every line of the record, of every work item and Feature,
  before `--kind` and `--about` narrow the list, so a finding a decision supersedes is
  not listed by `--live --kind finding`. The decision of a completed Spike has no ref
  and is always live.
  `fgraph knowledge --side project` and `--side process` (S-0309) list the lines of that
  side alone, in text and in json, narrowed after the live read as the mark is;
  a line placed on no side is in neither list, never guessed (Q-0022#2); another word
  is refused by the choices of the option, exit 2; with none it prints
  `no project knowledge lines in the record`, exit 0. `--unreached` ignores it.
  The read `fgraph knowledge --unplaced lists the lines placed on no side alone` (S-0315),
  in text and in json, narrowed after the live read as `--side` is; with `--side` beside it
  the command is refused, exit 2, its last line naming both options, and lists nothing;
  with none left it prints `no unplaced knowledge lines in the record`, exit 0.
  `fgraph knowledge --unreached` (S-0212) keeps, of the live lines, the standing ones whose
  item is completed or removed and that govern no file and are about no term, in the order
  of the list, narrowed by `--kind` and `--search`; a line whose item is a work item or a
  Feature still in Backlog or in progress is left out, as it is reached through its item
  and ends when the item lands. It is read by `src/flowgraph/across/knowledge_unreached.py`
  over `listed_knowledge` with live on, in text and in json; with none it prints
  `no unreached live standing lines in the record`, exit 0. `fgraph context` does not count
  them. A list with no live line prints `no live knowledge lines in the
  record`, with the kind and the term when they are given, and exits 0; the list has
  two formats: text, the default, and json (S-0155). `--format json` prints the lines
  the text lists for the same `--kind`, `--about`, `--search` and `--live`, in its order,
  as one JSON document `{lines: [...]}`, each line with `about`, `governs`, `item`,
  `kind`, `mark`, `noted` (the full ISO time), `ref`, `supersedes` and `text`; `null` for
  a mark it has none of and for the ref of the decision of a Spike, `[]` for an empty
  list, and `{lines: []}` where the text prints its one line of none; keys sorted, an
  indent of two, a newline, the same bytes on two runs. Any other format is refused,
  exit 2, before the record is read, naming both:
  `--format 'xml' is not text or json, the two formats of knowledge`. Both formats read
  one list, `listed_knowledge` of `src/flowgraph/across/knowledge_list.py`; the document is
  `knowledge_json` of `src/flowgraph/across/knowledge_document.py`. fgraph cuts it to no
  length. A SessionStart hook runs `fgraph context` (S-0183, the decision of 2026-11-30):
  it prints the text of `fgraph status`, then the open questions, the live lines marked
  open, newest first, each one line of at most 150 characters (a longer line is cut to its
  first 147 characters and three dots), none passed over, as many as `--budget`
  characters hold, 10000 where none is given, then the closing line `... N more: fgraph
  knowledge --live` that counts every live line left out. Of a live standing line it
  prints its first sentence (S-0261), ended by a full stop before a capital letter or the
  end of the text and cut to 200 characters with its three dots; no summary is stored
  beside a line, and `first_sentence` of `src/flowgraph/context/sentence.py` reads it
  from the text. A budget that is no whole
  number of 1 or more, or under what the status and the closing line take, is refused in
  one line, exit 2. It is of `READS`, so it takes no lock and writes nothing. Its modules
  are `src/flowgraph/context/model.py` (the budget and the cut, pure),
  `src/flowgraph/context/read.py` (the read of the record) and
  `src/flowgraph/parser/context.py` (the command).
- A blocked Task is kept as `state = "blocked"` with its `started` time, its
  `since` time, its `reason` and its `waiting_on`. Only a started work item's
  file may hold one, and it is read back through its start and its block.
  `fgraph block` blocks a started Task. A blocked Task is not started or
  completed, and its work item is not completed while it is blocked.
- `fgraph unblock` takes a blocked Task back to started, with the started
  time it had. Its reason, since and what it waited on leave the file, which
  keeps only what a state needs; git keeps the block. A Task that is not
  blocked is refused.
- A started work item of any kind is blocked and unblocked too (S-0138, on
  the developer's word on B-0025): `fgraph block S-0001 --reason <why>
  --waiting-on <what>` takes a `StartedWorkItem` to a `BlockedWorkItem` and
  says `blocked S-0001`; `fgraph unblock S-0001` takes it back to the
  `StartedWorkItem` it was, with its started time, its agent and its Tasks,
  and says `unblocked S-0001`. A `BlockedWorkItem` holds what a started one
  holds, then its reason, the time it is blocked since and what it waits on.
  Its file holds `state = "blocked"` with its `started` time, its `agent`
  when it has one, `since`, `reason` and `waiting_on`, read back through its
  start and its block; the unblock takes the three keys out of the file, and
  a blocked file with a blank reason is refused naming the file. Each is one
  write and one commit, `fgraph: block S-0001 in the record` and `fgraph:
  unblock S-0001 in the record`. Only a started work item is blocked: the
  block of one in Backlog is refused, `S-0001 is in Backlog: start it first`;
  of a blocked one, `S-0001 is blocked already`; of a completed or removed
  one, `S-0001 is completed already`, `S-0001 is removed already`; a blank
  reason or waiting on, `reason is empty`, `waiting on is empty`; and the
  unblock of one not blocked, `S-0001 is not blocked`. No Task of a blocked
  work item moves: its start, complete, block and unblock are refused naming
  the block, `T-0001 cannot start: S-0001 is blocked, waiting on <what>:
  unblock it first`, and the check of a Task of it is not run. A Task is
  still added to it and a line still noted. Its start, complete and hand are
  refused, `S-0001 is blocked: unblock it first`, and so is its landing,
  which drops the merge held; its amend is taken with its deviation, as a
  started one's; the remove of a Feature holding it is refused, `F-0001
  cannot be removed: S-0001 is blocked`. Its own remove is no longer refused: it is removed on main as
  a started one is (S-0148, below). `fgraph block` still takes a Task and a
  Feature, as before.
- The external name of a started or blocked work item whose Tasks are written
  in its worktree is written by `fgraph tracker push` in the file that
  worktree holds, one commit of its branch (B-0162): the store of main reads
  it there, as it reads the row and the detail of the work item, and the
  landing brings it to the file of `main`. Its file on `main` is not written,
  so the push is never refused after its counterparts are created.
- What `fgraph tracker push` last wrote of each counterpart is kept in
  `.fgraph/tracker-last.toml` (S-0284#1): a table per external name with the
  title it was created with, the state of its last step and `blocked`, `yes` or
  `no`, whether its item was blocked then (S-0286), committed in the push
  commit beside the files of the items that were named. It is no key of an
  item file, so no view of a work item changes; a counterpart created before
  the file has no title kept and is compared with the title of the record.
- A counterpart the tracker does not hold is a `GoneError` of the step, a `TrackerError` that
  `flowgraph.tracker.azure_step` raises for a 404 to the read of the counterpart and for no
  other answer, since Azure DevOps gives a 404 for a deleted work item and for one the token
  cannot read. `fgraph tracker push` names each in one `[WARN]` line and takes the steps after
  it. It creates none in its place, keeps its external name on the item and keeps what
  `.fgraph/tracker-last.toml` held of it. The exit stays 0. Where two or more counterparts named
  before the push are gone and the tracker held no other, the push ends as failed with exit 2,
  since a wrong organization or project answers so too. A move and the put-back of a pull take
  a `GoneError` as any `TrackerError`.
- The key `tracker.team` names the Azure DevOps team whose board shows the
  counterparts (S-0290). A push with it set and `tracker.area` or
  `tracker.iteration` unset reads the team's default area and its iteration once
  through `Port.read_team`; the iteration is the current one, and a team with no
  current one gives its default iteration, then its backlog iteration (S-0292) (`flowgraph.tracker.port_team`, the adapter
  `flowgraph.tracker.azure_team`), before any create, and fills what is unset
  through `flowgraph.tracker.team.resolved`; a set key wins, and with no team,
  or both keys set, no call is made. A team that gives none for an unset key
  refuses the push naming the key and the team. `fgraph tracker plan` reads the
  team the same way, through `flowgraph.command.tracker_plan.plan_said`, only
  when `tracker.team` is set and a key is unset: it prints the rows with the
  resolved values, then `# area: VALUE (tracker.team NAME)` or `(tracker.area)`
  and the same for the iteration, and with no token exits 2 naming
  `tracker.token-file`; it takes no lock. `fgraph tracker drift` reads the
  counterparts under `tracker.area`, else the team's area, through
  `flowgraph.tracker.team.area_under` (the team read once, and only then), and
  refuses naming `tracker.area` and the team when neither gives one; it needs
  no iteration (S-0291#1).
- A drift is a change made in the tracker since the record last wrote a
  counterpart: a title, a description or a state of it that differs both from
  what its item implies now and from what `.fgraph/tracker-last.toml` holds
  (S-0284#1); a state is no drift either when its bucket lists it
  (`tracker.state-BUCKET-also`), read as the bucket of the item, or when it is one a move of fgraph can
  have sent since that write, the mapped state of a bucket after the kept one
  and before the one of the item now (B-0212); of the tags, the blocked tag alone is a drift, as the field
  `blocked`, `yes` or `no`, compared with the flag of the item and the flag kept
  (S-0286). `fgraph tracker drift` lists each one, and each counterpart under
  the area that no item names and that carries the tag `tracker.tag-new` names
  (by default `fgraph`, matched whole) as new, and writes nothing; a person
  opts an item in by tagging it (B-0164#2).
- A counterpart is gone when the item in Backlog or started that names it has
  none among the counterparts the read of the area returned: it was deleted or
  moved out of the area, and the read cannot tell which. `fgraph tracker drift`
  lists it as the id, the external name and `gone`, after the drifts, and
  `fgraph tracker pull` lists it too, under every resolution, and writes nothing
  for it. A completed or removed item is not judged.
- A drift of a title or a description is resolved by `fgraph tracker pull`
  under the resolution `tracker.resolution-text` names (S-0285#1): `tracker`,
  the item takes the text of its counterpart, a started one with a deviation, a
  started work item in the file its worktree holds as the push writes its name
  (B-0162#3), a completed or removed one asked; `record`, the counterpart is
  put back through the `write_text` of the port; `ask`, the default, nothing is
  written and the drift is listed, and the push, which writes no text of a
  counterpart once created, leaves it alone. The resolution is a `StrEnum`,
  `Resolution`, beside the tracker table, and a key the tool `config_set`
  refuses. For one run, `--keep` answers as `--resolution record` and `--take`
  as `--resolution tracker`. After a pull under `tracker` or `record`, `.fgraph/tracker-last.toml`
  holds the `description` last written of each counterpart beside its title,
  committed with the item files, and a description equal to it is no drift.
  An answer for an id with no drift to answer is refused, exit 2 with nothing
  written, the whole call of two ids refused when one of them has none (B-0252).
- `fgraph tracker pull` also lists, after its other lines and under every
  resolution, each new counterpart (tagged `tracker.tag-new`, not in the removed
  state) as its name, `new`, its title and a `fgraph add` line with
  `--description` and `--external-name` and the parts of its criterion as
  `TODO` (S-0287#2); the kind is read back from the type and the kind tag by
  `flowgraph.tracker.new_lines`, the Story the fallback. For a Spike the description
  ends with each of the lines `falsified by:` and `budget:` its text lacks, each
  with no text after the colon, so `fgraph add spike` refuses the line until they
  are filled in. It writes nothing.
- A Risk is a row of the push as a work item is (S-0324): `flowgraph.tracker.push_rows` reads its
  row from the store with `HELD_KINDS`, its kind `risk`, its bucket from its state, its parent
  the Feature it is under; its type and tag are `tracker.type-risk` and `tracker.tag-risk`
  (`TRACKER_KINDS` of `flowgraph.record.config_key`), none until set, and a Risk with no type
  refuses the plan and the push as any kind does. An fgraph of 0.60.0 or older, which does not
  know the two keys, refuses every command on a record whose configuration holds either. What it
  depends on, and the items filed during it, make no link of the counterpart, whose parent is the
  counterpart of its Feature. A new counterpart read back as a Risk has no `fgraph add` line,
  since `fgraph add risk` takes no `--external-name`. `fgraph tracker` no longer warns of the
  Risks it leaves out.
- A drift of a state is a move of the item, never a text (S-0286#1): a
  counterpart moved to a state read as removed (`tracker.state-removed` or its list) is asked as any other state is, and
  put back under `record`; under `tracker` it removes its item, through
  `remove_named` on `main` as `fgraph remove` does, its reason naming the
  counterpart, who moved it (`System.ChangedBy`) and when (`System.ChangedDate`,
  in `time.zone`); the item is in Backlog or started, or a Feature the record
  lets go. The pure part is `flowgraph.tracker.pull_moves`, the shell
  `flowgraph.command.tracker_moved`. The blocked tag put on the counterpart of a
  started work item blocks it under every resolution, waiting on `the tracker`,
  and taken off unblocks it, through `block_named` and `unblock_named` in the
  file its worktree holds (B-0162#3); under `tracker` a removal wins over a
  block of the same item.
  Any other state, as `Done`, and the tag of any other item never move the
  item: under `record` the counterpart is put back by a step of the port, a
  `StepBack`, and its state and flag kept; under `tracker` and `ask` the drift
  is listed as asked, as is a move of an item not named when ids are given: a
  block of the two values, between the lines `<<<<<<< record`, `=======` and
  `>>>>>>> tracker`, with the two commands `--keep` and `--take` under its item.
- A completed item is kept as `state = "completed"` with its `started` and
  `completed` times and its `commit` sha. A started Story's file may hold
  completed and removed Tasks; a completed Story's file holds only completed
  and removed Tasks, since a Story completes once each Task of it is completed
  or removed, one whose every Task is removed too (S-0147).
- An item completed without a commit (Evidence) is kept the same way but for
  the `commit` key, which its file or its `[[tasks]]` table does not hold: a
  file without the key holds no commit, a value of the evidence in the model,
  so the files written before read as they are. Its row and its detail carry
  no commit: `fgraph status` lists such a work item under Completed with its
  id and its title alone, `S-0001  <title>`, and `fgraph show` lists no
  `commit` line of it, nor of a Task completed without one.
- A removed work item is kept as `state = "removed"` with its `removed` time
  and its `reason`, beside the fields and the Tasks it had: in Backlog when
  it is removed from Backlog; completed or removed when it is removed from
  InProgress. `fgraph remove` removes a work item in Backlog, started or
  blocked; a removed one takes no Task, no amend and no move, and leaves the
  queue as a started one does. A Feature in Backlog is removed too, its work
  items with it (below). A started or blocked work item is removed by
  `fgraph remove S-0001 --reason <why>` on main alone (S-0148); run in a work
  tree on another branch it exits 2 and writes nothing, `S-0001 is removed on
  main, in <path>: <work tree> is on <branch>`. With the development on, the
  whole work item is read from the worktree of its branch, as `fgraph show`
  reads its detail there, and the one file `.fgraph/items/S-0001.toml` is
  saved and committed on main, `fgraph: remove S-0001 in the record`; the copy
  of the worktree is left as it is, stale, as after a landing. Its completed
  Tasks are kept with their commits and each other Task is removed for its
  reason, or `superseded by S-0002` when the reason is blank and
  `--superseded-by S-0002` names what supersedes it, taken as from Backlog.
  A landing of it is then refused, and main stays where the remove left it.
- The branch and the worktree of a started or blocked work item removed go
  once the remove is committed, when main holds every commit of the branch:
  `removed branch wi/S-0001-<slug> in <path>` is said after `removed S-0001`,
  and `removed branch wi/S-0001-<slug>` for a branch with no worktree, which
  git deletes when merged. Otherwise both are left, with `left branch
  wi/S-0001-<slug> in <path>: main does not hold every commit of it`; the
  developer then removes them by hand, with `git worktree remove <path>` and
  `git branch -D wi/S-0001-<slug>`. A worktree holding a change is refused by
  git and left. A step git refuses exits 2 after the write, with its words
  and `-- S-0001 is removed, its branch wi/S-0001-<slug> is not`.
- A removed Task is kept in the file of its started work item as a
  `[[tasks]]` table with `state = "removed"`, its `removed` time and its
  `reason` after its `created` time, and no `started` time and no block
  (S-0147). `fgraph remove T-0001 --reason <why>` removes a Task in Backlog,
  started or blocked of a started work item, and says `removed T-0001 of
  S-0001`. It refuses, with exit 2 and nothing written, a Task of a work item
  in Backlog, `T-0001 cannot be removed: S-0001 is in Backlog`; of a blocked
  one, `T-0001 cannot be removed: S-0001 is blocked, waiting on <what>:
  unblock it first`; of a completed one, `T-0001 cannot be removed: S-0001
  is completed already`; of a removed one, `S-0001 is removed already`; a
  completed Task, `T-0001 is completed already`; a removed Task, `T-0001 is
  removed already`; a blank reason, `reason is empty`; and `--superseded-by`,
  `T-0001 is a Task: it is removed with --reason alone`. A removed Task
  refuses its start, its block and its complete as `T-0001 is removed
  already`, and its unblock as `T-0001 is not blocked`. `fgraph show` and
  `fgraph brief` list it under its title with `    bucket           removed`
  and `    reason           <why>`; the heading `Tasks (N)` still counts it.
- An Upkeep is kept as `items/U-0001.toml`, in the shape of a Story file:
  the same fields in each state, `started`, `completed` and `commit` once it
  has moved, and its Tasks as `[[tasks]]` tables, read back through the
  moves.
- A Bug is kept as `items/B-0001.toml`, in the same shape but for its
  criterion table: `observed` and `expected` where a Story has `given`,
  `when` and `then`, and `steps` and `seen_on` beside them for a Bug filed with
  them -- two keys read as a `Defect`, four as a `Reproduced`. A Bug filed with the id of a
  failing test holds `test` in place of `steps` (S-0260), read as a `FailingFile`; the keys
  are `observed`, `expected`, `test` and `seen_on`, and the key sets tell the forms apart.
  A file that holds the criterion of another kind is refused when it is read.
- A Story stated in invariants (`fgraph add story --invariant`, S-0251, S-0278)
  keeps `given`, `when` and `invariants`, a list of two texts or more, in its
  criterion table in place of `then`; a table that holds both `then` and
  `invariants`, or a single invariant, is refused naming the file when it is
  read. A table written before S-0278 holds the key `rules` for `invariants`; it
  is still read, and written back with `invariants`.
- A Story stated in cases (`fgraph add story --case`, S-0252) keeps `given`,
  `when` and `cases`, a list of two tables or more, `[[criterion.cases]]`, each
  an `input` and an `output`, in its criterion table in place of `then`; a table
  that holds both `then` and `cases`, a case missing its output, or a single
  case, is refused naming the file when it is read.
- A Spike is kept as `items/Q-0001.toml`, its criterion table holding its
  `hypothesis`. It is completed with the decision that answers it,
  `fgraph complete Q-0001 --commit SHA --decision TEXT --answer yes|no`, the
  commit given as the development needs it (Evidence), and `fgraph land` takes
  `--decision` and `--answer` the same way; the decision and the answer are
  kept beside the hypothesis they answer, as `decision` and `answer` in the
  criterion table. A Spike is not completed without its decision or its
  answer, no other kind and no Task takes one, and a file that holds a
  decision before the Spike is completed is refused. No state before
  Completed holds an Answer: the criterion of a work item in Backlog, started,
  blocked or removed is an `OpenCriterion`
  (`src/flowgraph/criterion/model.py`); the file of a Spike completed before
  its answer was taken is completed by the settle of its read, not through a
  started item that holds the Answer; and the answer of a closing is set in
  one place, `verified_work_item` of `src/flowgraph/work_item/moves.py`,
  which refuses a Spike, a file read included. A file of a Spike
  completed before the answer was taken holds none and is read as before; a
  file that holds an answer other than yes or no is refused naming the file.
  `fgraph show` lists the answer under the decision, and `fgraph knowledge`
  lists the decision with its answer. The answer is a type of its own
  (the word the `Decision` carries, `src/flowgraph/criterion/model.py`, checked when the Spike completes as `Reply`, yes or no), a decision given without its yes or no, and a Spike completed before the answer was taken, hold `NoReply` in its place, a value of the answer and never a missing one (U-0036), as no commit is `NoCommit`; `Replied = Reply | NoReply`,
  not the `Verdict` of `fgraph verify`, which answers the closing of a Story, a
  Bug or an Upkeep and refuses a Spike. That the hypothesis reads as a yes/no
  question is not checked.
- A Spike stated as options (`fgraph add spike --option --measure`, S-0274) keeps
  `options` and `measures`, two lists, in its criterion table in place of `hypothesis`,
  read as a `ComparisonFile`; once completed its `decision` and `answer` sit beside them,
  read as a `ChosenFile`, the answer any word. The key sets tell the forms apart, extra keys
  are refused, and a table of one option, no measure or an option twice is refused naming
  the file when it is read (`ComparisonError`). The view of a work item holds `options` and
  `measures`, none for every other form, filled through `criterion_compared` of
  `src/flowgraph/criterion/parts.py`.
- A Risk is kept as `items/R-0001.toml`, in the shape of a Story file but for its
  criterion table: `trigger`, `impact` and, where one is given, `response`, read as a
  `HazardFile` (`src/flowgraph/held/criterion_file.py`, S-0317).
- The Story, the Upkeep, the Bug and the Spike share one work item
  (`src/flowgraph/work_item/`): its state types (`WorkItem`,
  `StartedWorkItem`, `BlockedWorkItem`, `CompletedWorkItem`, `RemovedWorkItem`),
  its moves, its file and its commands. The kind -- its noun, the article before it, the
  prefix of its ids and the form of criterion it takes -- is a value the id
  carries, so `Story` and `StartedUpkeep` are names of those types and a
  Story tells itself from an Upkeep by its id. A work item carries the
  criterion its kind takes: a `Scenario`, its Given / When / Then, or for a
  Story `Invariants`, its Given, its When and two invariants or more in place of the
  Then (`src/flowgraph/criterion/invariants.py`, built only by `make_invariants`), or
  `Cases`, its Given, its When and two cases or more, each an input and its
  output (`src/flowgraph/criterion/cases.py`, built only by `make_cases`); a
  `Defect`, what is observed and expected, or a `Reproduced`, that with its steps and
  what it was seen on -- the Bug kind takes both, `fgraph add bug` files a `Reproduced`
  and a Bug filed before stays a `Defect`, and a `Failing`, that with the id of a
  test that fails in place of its steps (`src/flowgraph/criterion/failing.py`, built only by
  `make_failing`); or a `Hypothesis`, which its
  completion turns into an `Answer`, the hypothesis with its decision and its
  yes or no, or a `Comparison`, the options a Spike compares on its measures
  (`src/flowgraph/criterion/comparison.py`, built only by `make_comparison`), which its
  completion turns into a `Chosen`, the options and measures with its decision and one of
  its options as its answer, a word that is none of them refused by `settled`
  (`src/flowgraph/criterion/settle.py`); or a `Hazard`, the trigger, the impact and the
  response of a Risk (`src/flowgraph/criterion/hazard.py`, built only by `make_hazard`). `criterion_parts`,
  `criterion_rules` and `criterion_compared` read a criterion by name in
  `src/flowgraph/criterion/parts.py`. Each
  kind keeps only its kind, its id functions and those names; the kinds are
  listed once, in `src/flowgraph/store/store.py`: `KINDS`, the four the queue, the rows of
  status and the three relations that take no Risk read, and `HELD_KINDS`, those and the Risk,
  read by every other command (S-0317, S-0320, S-0325).
- An amend rewrites the parts of the criterion the work item has: `--given`,
  `--when` and `--then`, `--observed`, `--expected`, `--steps` and `--seen-on`, or
  `--hypothesis`, or `--option` and `--measure` (S-0276), which state a Spike of yes or
  no as a `Comparison` or replace those of one; `--hypothesis` is amended alone, and
  `--measure` alone on a question is refused (`ComparisonError`). A part of another form is refused. A Story stated in invariants
  keeps its invariants, or its cases, under `--given` or `--when`, and `--then` turns it back
  into one state; `--invariant` or `--case`, once per invariant or case, two or more,
  rewrites it to invariants or cases (S-0257), `--rule` being refused as renamed `--invariant` (S-0278), exactly one of the three given, and a Bug,
  a Spike, a Feature or a Task is refused them naming the part. A Bug filed before, a
  `Defect`, is given `--steps` and `--seen-on` together, which make it a
  `Reproduced`; one alone is refused, `B-0001 was filed without steps and seen
  on: amend --steps and --seen-on together`, exit 2. A `Reproduced` takes any of
  the four. A `Failing` takes `--observed`, `--expected`, `--test` and `--seen-on`,
  and is refused `--steps` as a `Reproduced` is refused `--test`: amend moves no Bug
  between the two.
- A Feature is kept as `items/F-0001.toml`: its id, its state line, its
  title, its description, its created time and its `criteria`, a list of one
  or more. It holds no Task. `fgraph add feature` adds one, on `main` as a
  work item is added, and `fgraph show` lists its criteria and its work items
  with their buckets.
- `fgraph show` takes the id of a work item of any kind or of a Feature
  (B-0003). A text that is neither an id nor the name of a term is refused
  naming every kind, the Feature and the term, `'T-0001' is no Story, Upkeep,
  Bug, Spike, Risk or Feature id nor the name of a term`; a text written `F-` and a
  number below 1 is refused as a Feature id, `a Feature id counts from 1: 0 is
  below 1`.
- `fgraph start`, `fgraph complete`, `fgraph amend` and `fgraph remove` take
  a Feature too, so their refusal of a wrong id names it (B-0018): start and
  complete, which take a Task as well, `'X-1' is no Story, Upkeep, Bug,
  Spike, Risk, Task or Feature id`; amend `'X-1' is no Story, Upkeep,
  Bug, Spike, Risk or Feature id`, remove `'X-1' is no Story, Upkeep, Bug, Spike, Risk, Task or
  Feature id`. A text written `F-` and a number below 1 goes to
  the Feature and is refused as a Feature id by each of the four, `a Feature
  id counts from 1: 0 is below 1`.
- A Feature has a state of its own, kept in its file as that of a work item
  is (S-0052): `state = "backlog"` for a `Feature`, and `state = "started"`
  with its `started` time, kept to the second, for a `StartedFeature`. A
  started one is read back through the move, so a file holds no state the
  move could not reach: a started time without `state = "started"`, or that
  state without its time, is refused when the file is read.
- A `CompletedFeature` is kept as `state = "completed"` with its `started`
  and its `completed` time and, when it has one, its `commit` (S-0054): one
  completed without a commit is written without the key, as a work item is.
  It is read back through both moves, so a completed time or a commit under
  another state, that state without its two times, and a commit that is no
  sha are refused when the file is read.
- A `BlockedFeature` is kept as `state = "blocked"` with its `started` time,
  the time it is blocked `since`, kept to the second, its `reason` and its
  `waiting_on` (S-0056), the keys a blocked Task holds. It is read back
  through the start and the block, so a block under another state, or that
  state without one of the three, is refused when the file is read. The
  unblock writes a `StartedFeature` with the started time it had: the three
  keys of the block leave the file.
- A `RemovedFeature` is kept as `state = "removed"` with its `removed` time,
  kept to the second, and its `reason` (S-0058), the keys a removed work item
  holds, beside the fields it had in Backlog and no started time and no
  block, those of a started or blocked Feature being dropped (S-0125). It is read
  back through the remove, so a removal under another state, or that state
  without one of the two, is refused when the file is read.
- A Feature file without a state line reads as a Feature in Backlog. Every
  Feature written before it had a state is such a file, and reads as it is;
  the next write of that Feature holds the line.
- This reverses the developer's decision of 2026-11-21 that a Feature has no
  state line and that its bucket, as everything about it, is derived from the
  states of its work items. The developer's words of the same day reversed
  it, in the agent's wording: a Feature is part of the Backlog and just holds
  a couple of work items; starting it, when git is used for the development
  as well, starts its work items one by one in separate branches; they are
  completed but all stay in progress; when all are completed the Feature
  moves to Completed; a Feature can be blocked, or gets blocked when its
  child work item is blocked. The principle F-0002 was planned and filed
  under: a Feature is to its work items what a work item is to its Tasks --
  it cannot start without one, its work item cannot start before it, one is
  started at a time, the completed ones stay inside it and are counted, it
  completes with the last, and a blocked one marks it.
- The work items of a started Feature start side by side, limited by
  `[development] parallel` alone, what the work item depends on, its Task and
  its slug: no Feature holds one started at a time. This replaces the
  decision of 2026-11-21 that a Feature starts its work items one by one, on
  the developer's word of 2026-11-23 (S-0111). The completion of a work item
  still starts the next one of its Feature, now beside those still started,
  and the start of a Feature still starts one work item. The passages below
  that say one at a time are the history of that decision.
- `fgraph start F-0001` starts the Feature and its first work item with it,
  in one write and one commit, `fgraph: start F-0001 in the record`, and says
  `started F-0001 with S-0001`. The first work item is the first of its work
  items in Backlog in the order they start in (Order), so a Feature that
  holds completed work items starts with the next one. That work item is
  started as any other: with the development on, its branch is checked out in
  its worktree at the commit of the start, `--slug` naming the branch, and
  the start is held to `main`. The move `start_feature_item` of
  `src/flowgraph/command/start.py` saves the Feature alone and returns
  `FeatureStarted`, and `reacted` of `src/flowgraph/command/react.py` starts and
  saves its first work item in the same write, a failure putting every file
  back and raised (U-0039).
- The start of a Feature is refused with exit 2 and nothing written: a
  Feature started already, `F-0001 is started already`; a blocked one,
  `F-0001 is blocked: unblock it first`; a completed one,
  `F-0001 is completed already`; a removed one,
  `F-0001 is removed already`; one with no work item in Backlog,
  `F-0001 has no work item in Backlog to start with`; one whose first work
  item has no Task, `F-0001 cannot start: S-0001 has no Task to start with`;
  with the development on, one whose first work item in start order has no Task
  (a Feature needs Tasks on its first work item alone), `F-0001 cannot start:
  S-0001 has no Task to start with`;
  with the development on and `development.driver` agent, one whose work item
  in Backlog has no complexity, the first in start order named, `F-0001 cannot
  start: S-0002 has no complexity to start with: set it with fgraph amend
  S-0002 --complexity low, medium or high`; with the development on, one whose
  first work item has its branch there already,
  `F-0001 cannot start: the branch wi/S-0002-<slug> is there already -- delete it or give another --slug`;
  and a start `[development] parallel` refuses (below).
- A work item does not start before its Feature: the start of a work item in
  Backlog under a Feature that is not started is refused with exit 2, naming
  the Feature and the command that starts it, `S-0001 cannot start: F-0001 is not started: fgraph start F-0001 starts it`.
  The alternative, that the start of a child starts its Feature, was shown
  with the plan and not taken.
- The work items of a started Feature start side by side: the start of a
  work item of a started Feature beside another started work item of it
  passes, and `fgraph start` of it is for the one the completion of one
  before left in Backlog (below) as for any other. What refuses it is
  `[development] parallel`, a dependency not completed, a missing Task and a
  title that gives no slug.
- The rule that the Feature is started is asked at the start of a work item
  in Backlog and nowhere else: no Task write asks it, and a completion asks
  it of the next work item it starts alone (below), never of the one it
  completes. So a work item started under a Feature that was never started,
  as in a record whose work items were started one by one before a Feature
  had a state, is worked and completed as before.
- The Feature starts its work items, the reading of S-0053 as written: the
  completion of a work item under a `StartedFeature` -- by `fgraph complete`
  or by `fgraph land` -- starts the next work item of the Feature in the same
  write. The next one is the first of its work items in Backlog in the order
  they start in (Order), the one `fgraph start F-0001` would start, and it
  starts beside the work items of the Feature still started. It is
  started as `fgraph start` of it starts it, by the same rules:
  `[development] parallel`, a Task to start with, and a
  branch named by the slug of its title; no `--slug` names it. The
  alternative, that the developer starts each work item with `fgraph start`,
  was shown with the plan and not taken: by the developer's words of
  2026-11-21 starting a Feature starts its work items one by one. The
  developer's word of 2026-11-23 kept the completion's start; that the
  coordinator starts each work item is a Story of its own, later.
- The completion names the start on a line of its own after its own,
  `completed S-0001 at 677f9b0` then `started S-0002`, and the one commit of
  the record holds the two files, worded `fgraph: complete S-0001 and start
  S-0002 in the record`. With the development on the branch of the next work
  item is checked out in its worktree at that commit of the record, and named
  on a third line, `branch wi/S-0002-<slug> in <path>`. `fgraph land` says
  `landed S-0001 at 677f9b0`, its run lines, `started S-0002` and that line: it commits the
  record, removes the worktree and the branch it landed, and makes the branch
  of the next one last, so a worktree git refuses leaves the landing whole
  and says `S-0002 is started, its branch is not`.
- A next work item that cannot start is left in Backlog, and the completion
  stands: it is never refused or put back for it. It exits 0, its commit is
  that of a completion alone, `fgraph: complete S-0001 in the record`, and the
  line after it says `not started:` and the refusal of that start. One
  without a Task: `not started: S-0002 has no Task to start with`. One with
  no complexity, `development.driver` agent: `not started: S-0002 has no
  complexity to start with: set it with fgraph amend S-0002 --complexity low,
  medium or high`. One `[development] parallel` refuses: `not started: S-0002 cannot start:
  development.parallel = 1, started already: S-0003`. One whose title
  gives no slug. One under a blocked Feature (below). One added to a started
  Feature with no Task waits: the add does not refuse it.
  `fgraph start S-0002` on `main` starts it once the refusal is gone.
- A completion starts no work item when the Feature holds none in Backlog --
  the last one completes the Feature (below) -- when the work item stands
  alone, and under a Feature never started or completed already. The
  completion of a Task starts none.
- A Feature is completed with its last work item, the developer's words of
  2026-11-21 as S-0054 built them: the completion of a work item under a
  started Feature that leaves each work item of it completed or removed
  completes the Feature in the same write. The `CompletedFeature` holds the
  completed time of that work item and its evidence -- the commit it was
  completed in, none with the development off (Evidence). `fgraph complete`
  names both, `completed S-0002 at 677f9b0` then `completed F-0001 at
  677f9b0`, and the one commit of the record holds the two files, worded
  `fgraph: complete S-0002 and F-0001 in the record`. The move saves the work
  item alone and says so in `Written.happened`, and `reacted` of
  `src/flowgraph/command/react.py` completes the Feature, starts the next work
  item and restores the files when the save of the Feature is refused, in the
  same write and the same commit (U-0038). `fgraph land` completes
  the Feature the same way, in the commit of the record its complete makes,
  at the commit the landing leaves `main` on: `landed S-0002 at 677f9b0`,
  its run line, then `completed F-0001 at 677f9b0`.
- Only a completion completes a Feature. A completion that leaves a work item
  of it in Backlog or started leaves the Feature started -- it starts the
  next one in Backlog (above) -- and so does the
  removal of its last work item in Backlog: that Feature stays in InProgress
  with every work item it holds completed, `F-0001  1/1 W  <title>`. A
  removed work item holds nothing back and counts in neither number of the
  progress. `fgraph complete F-0001` is the way to Completed of such a
  Feature (B-0013): it completes a started or blocked Feature once each work
  item of it is completed or removed, now, in the commit of its last completed
  work item, none when none is. It is refused naming the first work item
  neither completed nor removed, for a Feature in Backlog, completed or
  removed, and when given `--commit`. A landing reads the Feature of its work
  item while the merge is held, so a Feature the record does not hold refuses
  it before `main` moves. `fgraph remove F-0001` is the way out of a Feature
  whose criteria were not met, as `fgraph complete F-0001` is of one whose
  were (S-0125).
- The work item is saved before the Feature, and on `main`: `complete_item`
  saves the work item alone, `reacted` of `src/flowgraph/command/react.py` then
  saves the Feature, and a refused save of the Feature puts every file of the
  record back with `store.restore_files()` and raises; the file of a Feature is
  no file of the branch of a work item (below). A work item
  completes on `main` alone, as it starts there (B-0014): `fgraph complete`
  of a work item run on its branch, or on any branch but `main`, is refused
  with exit 2 and nothing written, `S-0002 completes on main, in <checkout>:
  <worktree> is on wi/S-0002-<slug>`, so the next work item its completion
  starts is started on `main`, and a work item is never left completed on its
  branch for its landing to refuse. A Task completes anywhere. `fgraph land`
  runs on `main`, where it saves both.
- A started Feature is blocked and unblocked as a Task is (S-0056), the
  developer's words of 2026-11-21, "a Feature can be blocked": `fgraph block
  F-0001 --reason <why> --waiting-on <what>` takes a `StartedFeature` to a
  `BlockedFeature` and says `blocked F-0001`; `fgraph unblock F-0001` takes
  it back to a `StartedFeature`, with the started time it had, and says
  `unblocked F-0001`. Each is one write of the file of the Feature and one
  commit, `fgraph: block F-0001 in the record` and `fgraph: unblock F-0001 in
  the record`, made on `main` alone as every write of a Feature: on the
  branch of a work item it is refused, `F-0001 is not written here: the
  branch wi/S-0001-<slug> writes S-0001 alone`. Only a started Feature is
  blocked, the reading of S-0056: the block of one in Backlog is refused,
  `F-0001 is in Backlog: start it first`; of a blocked one, `F-0001 is
  blocked already`; of a completed one, `F-0001 is completed already`; and a
  blank reason or a blank waiting on, `reason is empty`, `waiting on is
  empty`. The unblock of a Feature that is not blocked is refused, `F-0001
  is not blocked`. No refusal is a new one: each is that of a Task, naming
  the Feature. A text that is the id of no work item, Task or Feature is
  refused by both commands naming every kind (B-0015, S-0138), `'X-0001' is
  no Story, Upkeep, Bug, Spike, Risk, Task or Feature id`, and one written `F-` or
  `T-` and a number below 1 as an id of its kind, `a Feature id counts from
  1: 0 is below 1`.
- While a Feature is blocked no further work item of it starts, and its
  started one goes on, the reading of S-0056. `fgraph start` of a work item
  of it in Backlog is refused naming the block, `S-0002 cannot start: F-0001
  is blocked, waiting on <what>: unblock it first`. The completion of its
  started work item, by `fgraph complete` or by `fgraph land`, stands and
  starts no next one: it says `not started:` and that refusal, as for any
  next work item that cannot start (above). The started work item is not
  asked: its Tasks are added, started, blocked and completed as before, in
  its worktree with the development on, and it is completed and landed as
  before. The completion of its last work item completes the Feature,
  blocked or not, `BlockedFeature` to `CompletedFeature` with the started
  time it had: a block holds back a start, never a completion. The
  alternative, that every write under a blocked Feature is refused, the
  Tasks of its started work item among them, was shown with the plan of
  S-0056 and not taken.
- The unblock of a Feature starts its next work item only when none of it is
  started: the first of its work items in Backlog in the order they start
  in, by the same rules as the start the completion of one makes (above). It says
  `unblocked F-0001` then `started S-0002`, the one commit holds the two
  files, worded `fgraph: unblock F-0001 and start S-0002 in the record`, and
  with the development on the branch of that work item is checked out in
  its worktree at that commit and named on a third line. While a work item
  of the Feature is started or blocked the unblock starts none and says
  `unblocked F-0001` alone. A next work item that cannot start is left in Backlog and
  the unblock stands: the line after it says `not started:` and the refusal
  of that start, and its commit is that of the unblock alone.
  `unblock_named` of `src/flowgraph/command/block.py` saves the Feature alone
  and returns `FeatureUnblocked`, and `reacted` of
  `src/flowgraph/command/react.py` starts its next work item in the same
  write (U-0055).
- A completed Feature takes no start and no work item added under it: `fgraph
  start F-0001`, and an add with `--parent F-0001`, are refused with exit 2,
  `F-0001 is completed already`. Its completed work items stay within it:
  they are counted in its progress, listed by `fgraph show`, and on no line
  of `fgraph status`.
- A Feature in Backlog, started or blocked is removed with its reason, as a
  work item is (S-0058, S-0125): `fgraph remove F-0001 --reason <why>` takes
  a `Feature`, a `StartedFeature` or a `BlockedFeature` to a
  `RemovedFeature`, with its removed time and its reason and no started time
  and no block, and says `removed F-0001`. Its work items in Backlog are
  removed with it, each for the same reason, decided when S-0058 was ordered: a Feature is to its work items what a work
  item is to its Tasks, and a removed work item keeps its Tasks within it.
  Nothing is deleted: each work item keeps its file, its Tasks and its
  `parent`. The alternative, that its work items are left standing alone, was
  open on the Story and not taken. The Feature and its work items are one
  write and one commit, `fgraph: remove F-0001 in the record`, the Feature
  saved first (`_remove_feature` of `src/flowgraph/command/remove.py` returns
  `FeatureRemoved`, and `reacted` removes its work items in Backlog after it, in
  the same write, a failure putting every file back and raised, U-0039), on `main` alone as every write of a Feature: on the branch of
  a work item it is refused, `F-0001 is not written here: the branch
  wi/S-0001-<slug> writes S-0001 alone`, with nothing written. The queue is
  not written: the Feature and its work items leave it as any item that
  leaves the Backlog does (Order).
- A Feature is removed by its own state, once no work item of it is started:
  a completed or a removed one is refused, `F-0001 is completed already`,
  `F-0001 is removed already`; so is a blank reason, `reason is empty`, and
  a Feature the record does not hold. A started or blocked Feature whose
  work item is started is refused naming the first such one, `F-0001 cannot
  be removed: S-0001 is started already`; a completed work item of it stays
  as it is, with its parent, as does one removed before, with the reason it
  had. A Feature never started that holds a started or a completed work
  item, as one whose work items were started before a Feature had a state,
  is refused naming the first such work item, `F-0001 cannot be removed:
  S-0001 is started already`, `F-0001 cannot be removed: S-0001 is completed
  already`. Nothing is written then. No refusal is a new one: each is that
  of a work item, naming the Feature. While a work item of it is started or
  blocked, `fgraph remove F-0001` still refuses, so that work item is removed
  first (S-0148); the remove of a started work item of a started Feature
  starts no other work item and completes no Feature, as the remove of one in
  Backlog does not, and the Feature stays started.
- `fgraph status` lists a removed Feature under Removed as a removed work
  item is listed, its id, its title and its reason, `F-0001  <title>  --
  <reason>`, among the removed work items, by the time it was removed (Order). The line holds no
  progress, alone among the lines of a Feature: its reason stands in its
  place, as the work items under it are removed, or completed before it was.
  Its work items are on no line of their own, as under a Feature of any
  bucket: those removed with it, a completed one, and one removed before it,
  which had its own line until then. A work item removed under a Feature that is not removed keeps its
  line. `fgraph show` of a removed Feature lists `bucket       removed` and
  under it `reason       <reason>`, as the show of a removed work item does,
  then its criteria and its work items, each in its own state, `Removed` or
  `Completed`; `fgraph show` of a work item removed with it lists the same
  reason.
- A removed Feature takes no move, no amend and no work item: `fgraph start
  F-0001`, `fgraph amend F-0001`, `fgraph block F-0001` and an add with
  `--parent F-0001` are refused with exit 2, `F-0001 is removed already`; an
  amend that puts a work item under it, `S-0002 cannot be put under F-0001:
  F-0001 is removed already`; its unblock, `F-0001 is not blocked`, as that
  of a Task of a removed work item; and a reorder that names it, `F-0001 is
  not in Backlog`. Its work items are removed, so they take no Task, no
  amend and no move either.
- A Feature never started is completed by nothing: the completion of its last
  work item writes that work item alone, and the Feature keeps the bucket its
  work items derive, Completed, with no commit. So a record whose Features
  were worked before a Feature had a state lists them as it did.
- `[development] parallel` alone limits the work items of a Feature started
  at once, replacing what was decided when S-0052 was ordered, that a Feature
  starts its work items one by one: `parallel` counts every started work item
  of the record, those of a Feature among them, and with it left out nothing
  limits them. The start of a Feature starts one work item, so
  `parallel` refuses it as it refuses that one, naming the Feature: `F-0001
  cannot start: development.parallel = 1, started already: S-0002`. It is
  asked once the Feature is known to start, so a Feature started already, or
  without a work item in Backlog, is refused for that. The next work item a
  completion starts is counted the same, once the completed one no longer
  is: refused, it stays in Backlog and the completion stands (above).
- The bucket of a Feature is read from its state and its work items. A
  `StartedFeature` is in InProgress, a `BlockedFeature` too, a
  `CompletedFeature` in Completed and a `RemovedFeature` in Removed, each by
  its own state. A Feature never started keeps the bucket its work
  items derive: Completed when each is completed or removed; InProgress once
  one is started or completed while another is not; Backlog otherwise, as
  with no work item. So a Feature whose file holds no state line is listed as
  it was, and `fgraph start` of it starts its next work item in Backlog. This
  reverses, for a started Feature alone, the reading of S-0052 that listed it
  under Completed once each of its work items was completed or removed.
- A work item under a Feature holds `parent = "F-0001"` in its file, and
  carries it through every move. A file without the key holds a work item
  that stands alone: standing alone is a value of `parent` in the model, and
  the files written before the Feature read as they are. `--parent` is given
  when the work item is added and names a Feature the record holds; an amend
  gives it again, a Feature or `none`, while the work item and the Features
  it moves between are in Backlog (Amendment).
- A work item under a Feature that names a criterion of it holds `realizes =
  2`, a whole number from 1, right after `parent` and only when it names one;
  a file without the key reads as none. A file holding `0`, or the key with no
  `parent`, is refused naming the file. Every move carries it.
- Nothing more is kept for a criterion met: `fgraph show` of a Feature derives
  it at each read from the rows of the work items under the Feature, as the
  bucket of a Feature never started is. It numbers the criteria as
  `Criteria (2), met 1 of 2`, and a line reads `  1  met      <text>  S-0001`,
  with the ids of the work items that realize it, or `  2  not met  <text>`
  alone when none does. A criterion is met when a work item that realizes it
  is completed; one is enough when several realize it. A removed work item is
  not counted, as the progress of a Feature does not hold it; a completed work
  item verified no still counts, since it stays completed. A work item whose
  number the Feature does not have is on no criterion. `fgraph show` has no
  JSON, and the text and the JSON of `fgraph status` do not change.
- The completion of a Feature does not read its criteria: a Feature is
  completed by its last work item, or by `fgraph complete`, whether or not each
  criterion is met, without a word. This is the smallest reading of the
  Finding kept open on F-0013 (refused, warned or silent); the decision is the
  developer's.
- `fgraph status`, a frame of `fgraph watch` and `fgraph context` head each bucket with a
  word: Backlog, In Progress, Completed and Removed. The developer's request of 2026-12-01
  and the decision of 2026-12-04 (S-0200) chose the words; the JSON of status keeps the
  names backlog, in-progress, completed and removed, and so do the keys of the configuration.
- `fgraph status` lists a Feature inside its bucket, as one line in place of
  its work items, the developer's words of 2026-11-21: a Feature is an
  umbrella, part of the Backlog, that just holds a couple of work items. The
  line is its id, its progress and its title, `F-0001  1/3 W  <title>`, in
  its bucket (above), placed there as Order says; a Feature of the Backlog
  reads [n W] (S-0198, the developer's request of 2026-12-01 for fgraph watch,
  extended to fgraph status by the decision of 2026-12-04); under Completed the line
  holds no progress, the Feature listed whole (S-0134). It is one
  item of that bucket: counted once beside the heading and once toward the
  top of it. Its work items in Backlog are listed on no line of their own; the completed ones
  of a Feature in progress are listed under its line and counted beside no heading, and
  those of a completed or a removed Feature stay on no line. They are counted in its
  progress, and `fgraph show` of the Feature lists them with their buckets,
  those in Backlog in the order they start in (Order). A started one is
  listed under the line of its Feature (Order), and a removed one keeps its
  line under Removed while its Feature is not removed itself (above).
- A completed Feature is listed under Completed with its commit between its
  id and its title, `F-0001  677f9b0  <title>`, and no count of its work
  items (S-0134): the commit stands right after the id, as the commit of a
  completed work item stands before its title, so a line cut to the width
  keeps it. The JSON keeps the progress of a completed Feature. One completed without a commit, and
  a Feature never started that is derived Completed, are listed without one,
  `F-0001  2/2 W  <title>`. `fgraph show` of a completed Feature lists
  `bucket       completed` and under it `commit       677f9b0`, the commit
  line only when it has one, as the show of a work item does.
- This reverses the developer's decision of 2026-11-21 that listed the
  Features of a record in a block of their own above the buckets: the heading
  `Features` with their count, listed only when the record held a Feature,
  then each Feature by number with its id, its progress, its derived bucket
  and its title, `F-0001  1/3 W  InProgress <title>`, while the status stayed
  flat -- a work item under a Feature in its own bucket, and the buckets,
  their counts and the order of the Backlog those of the work items. No
  heading `Features` is listed any more, and the line of a Feature no longer
  names its bucket: the heading it stands under does.
- The progress of a Feature is derived from its work items, the developer's
  decision of 2026-11-21: `<completed>/<all> W`, the work items under it that
  are completed of all it holds, written as board 1's watch writes it. A
  removed work item is counted in neither number, a started or a Backlog one
  only in the second, and a Feature without a work item reads `0/0 W`. Every
  Feature is listed with it, in any bucket of the flow but Completed:
  `F-0001  1/3 W  <title>`; a Feature of the Backlog reads [n W] (S-0198, the
  developer's request of 2026-12-01 for fgraph watch, extended to fgraph status
  by the decision of 2026-12-04). A removed one alone is listed without it
  (above), and a completed one with no count, its progress kept in the JSON
  (S-0134).
- A Feature takes every operation of a work item, each built: it is added
  and shown, reordered in the queue (Order), started with its first work
  item, its next work item started with the completion of the one before,
  completed with its last work item, blocked and unblocked while it is
  started, marked in the status by a blocked Task of its work item, derived
  and kept in no file (Order), amended in Backlog, given a work item in
  Backlog or left by one (Amendment), and removed from the Backlog with its
  work items (above).
- Each kind reads the files of its own prefix. A file with a prefix no kind
  knows is left alone; nothing reports it yet. An `items/SP-0001.toml` of an
  older record, written while a Spike was `SP-0001`, is such a file: it is
  neither read as a Spike nor renamed, so no command lists it or takes its
  id. So is an `items/ST-0001.toml` of an older record, written while a Story
  was `ST-0001`: it is neither read as a Story nor renamed.
- A command loads a work item whole, changes it and saves it whole. The file
  is validated as it is read; a write is read back before it replaces the
  file.
- A write whose file reads back different is refused as every other refusal
  is (B-0039): exit 2, one line naming the file, `fgraph: error: <path>:
  the Story written reads back different`, or the Feature, the term or the
  queue, and the file as it was (`WorkItemMismatchError`,
  `FeatureMismatchError`, `TermMismatchError` and `QueueMismatchError` are in
  `REFUSED` of `src/flowgraph/parser/refusals.py`). `KindError`,
  `NoFeatureStoreError`, `NoTermStoreError` and `NoSettingsStoreError` are
  contracts no record reaches: a kind is made once from constants at import
  (`src/flowgraph/work_item/id.py`), and `open_files` of
  `src/flowgraph/store/store.py`, the store `main()` gives `run()`, keeps the
  Features, the terms and the settings of its record, so a store built
  without them is one a test builds.
  A command fgraph refuses leaves every file of the record
  as it was before the command (B-0073): `run()` of `src/flowgraph/cli.py`
  restores the files the command wrote before it says the refusal, so a
  refused completion leaves no completed work item behind.
- A text UTF-8 cannot encode -- an argument holding a byte that is no UTF-8,
  which the command line decodes with surrogateescape -- is refused at the
  write, before any file is made: exit 2, `fgraph: error: <path>:
  'a t\udcfftle' cannot be written as UTF-8`, the file as it was and no `.tmp`
  file beside it (B-0042, `UnwritableTextError` of `src/flowgraph/held/file.py`).
  Before it the command ended in a traceback and left `<id>.toml.tmp`.
- A file name that is no UTF-8 -- one git lists as the disk spells it, a byte `\xe9` in
  `src/caf\xe9.txt` -- is read with the byte kept (`run_git` of
  `src/flowgraph/development/git_command.py` decodes with surrogateescape, as os.fsdecode
  reads a name) and printed with each such byte as `\udcXX`: `src/caf\udce9.txt`, on stdout
  and on stderr alike (B-0214, `main()` of `src/flowgraph/entry.py`), so no command ends in a
  traceback on it. No text of a Task holds it, the record being UTF-8, so `fgraph commit` and
  `fgraph complete` refuse it as a file the brief does not name, unless a directory word of
  two segments or more, `src/sub/`, starts it; a path built from the name is handed back to git
  as the same bytes.
- A file of a work item, of a Feature or the queue that holds none of them
  -- no TOML, a commit that is no sha, two started Tasks, the criterion of
  another kind -- is refused as every other refusal is (B-0019): exit 2,
  nothing written, one line naming the file and why, `fgraph: error:
  <path> holds no Story: <why>`, `holds no Feature: <why>` or `holds no
  queue: <why>`, never a Python traceback.
- A file of `items/` whose id is not the name of the file -- one copied by
  hand, as `items/S-0003.toml` holding the id `S-0001` -- is refused when the
  record is read, by every command, exit 2 and nothing written:
  `fgraph: error: <path> holds no Story: its id is S-0001, not S-0003`. A
  Feature file is refused the same, with `holds no Feature`, as a term file
  named for another term already was (B-0041); before it, a write to the id of
  the name went to the file of the other item.
- A file of a work item, of a Feature, of a term or the queue that holds a
  key the model does not take, or a state it does not know, or lacks a key
  its state takes, is refused in one line in the words of fgraph naming the
  file and the key or the state (S-0109), the first such error alone: `fgraph:
  error: <path> holds no Story: token is no key of the state backlog`,
  `holds no Story: started is missing, which the state blocked takes`,
  `holds no Story: state is "doing": it takes backlog, started, blocked,
  completed or removed`, `holds no term: token is no key of the file`; a
  value of the wrong type is named with its value and the message of the
  validator, `title is 3 in the state backlog: Input should be a valid
  string`; never the lines of the validator nor its link to errors.pydantic.dev,
  as before 2026-11-24. The words are `file_refusal` of
  `src/flowgraph/held/file_refusal.py`, the shape of the refusal of a
  `config.toml`.
- Each time of a file -- created, started, since, completed, removed, noted,
  the `on` of verified, the added of a term -- is read with its offset. A
  file that writes one without, a day alone as `created = 2026-10-11` or a
  time with no offset, is refused when the record is read (B-0026), by every
  command, exit 2 and nothing written, in one line naming the file, the key
  and what is written: `fgraph: error: <path> holds no Story: created =
  2026-10-11 is a time with no offset: write it with one, as 2026-01-01
  09:00:00+00:00`. An `amend` no longer rewrites the day as a time with no
  offset.
- The queue of the Backlog (Order) is one file beside `items/`, `queue.toml`:
  a `backlog` list of the ids placed, in their order -- the ids of work items
  and of Features, `F-0001` beside `S-0001`. A record without the file holds
  the empty queue. A reorder writes the whole Backlog as it is then listed,
  so an id that has left the Backlog drops out at the next reorder; `add`,
  `amend`, `start` and `complete` never write the file.
- That one list holds the lines of the Backlog -- the work items standing
  alone and the Features -- and the work items in Backlog under a Feature,
  those of a Feature that has left the Backlog too. Two orders are read from
  it and no other: the order of the lines, from the ids of the work items
  standing alone and of the Features; and inside each Feature the order its
  work items start in, from the ids of the work items under it. Where the id
  of a work item under a Feature stands among the ids outside its Feature
  says nothing. The whole Backlog a reorder writes is that list as it then
  reads -- the ids placed, then the ids nobody placed: the lines as added,
  then the work items under a Feature as added -- with the one id moved right
  before the other and every other id where it was. So the order of the lines
  and the order inside each Feature both survive a rewrite, whichever of the
  two the reorder changes, and a file written before the queue placed a
  Feature, whose work items under a Feature were placed among those of their
  Feature, reads as it did.
- A work item whose parent an amend changes keeps its entry in that list,
  since the amend never writes it; the entry is read in the order its new
  parent gives it. Put under a Feature, it is on no line of the Backlog and
  starts where its id stands among the ids of the work items of that
  Feature. Taken out, it is a line of the Backlog where its id stands among
  the ids of the lines. One never placed follows the placed ones as it was
  added, in either order.

A record is layered by its configuration, the developer's request of
2026-11-21, which names three layers: the items and their lifecycle, kept
always; their commits on `main`, to be turned off; the development beside the
source code, to be turned on. The record is meant to be used without the
development too.

- The configuration is one file beside `items/`, `config.toml`, a table per
  layer. A record without the file holds the defaults, and so does a table or
  a key the file leaves out.
- `[development] enabled` turns the development on: the branch and the
  worktree of a start, the scoping of a branch, the landing. It is off by
  default, the reading the developer agreed when the plan was filed on
  2026-11-21.
- With the development off the start of a work item is a write as any other:
  committed on `main`, with no branch, no worktree and no warning. Its Tasks
  are written on `main`, it is completed with `fgraph complete`, and
  `fgraph land` is refused with exit 2 naming the key, `development.enabled`.
- With the development off `fgraph complete` takes no commit, of a Task as of
  a work item; with it on it needs `--commit` and is refused with exit 2
  naming the option and the key without it (Evidence).
- The rules that read a branch `wi/<id>-*` stay as they are: without the
  development `fgraph` makes no such branch, so none scopes a write and no
  worktree takes the Tasks of a started work item; on the trunk too no such
  branch is made.
- With `enabled = true` the start, the scoping and the landing are as this
  section states them below.
- `[development] mode` is where a work item is developed, `branch` or `trunk`
  (S-0096). `branch`, the default, is the development this section states.
  `trunk` is for a repository whose work tree is the live artifact, the words
  of the note being work on main, no worktree: a start is committed on `main`
  and makes no branch and no worktree, the Tasks are started, checked and
  completed in the checkout of `main`, and the work item is completed with
  `fgraph complete S-0001 --commit` at the commit of `main` given.
  `fgraph land` is refused with exit 2 before any git step, `S-0001 cannot
  land: development.mode = trunk makes no branch to land -- complete it with
  fgraph complete S-0001 --commit SHA`, so the gate, the push and the tag of
  the delivery, steps of a landing, are not taken. The model is `Mode` and
  `branched` of `src/flowgraph/record/layers.py`; a word that is neither is
  refused naming the key and the two words.
- The start of a work item is held to `main` with the development on or off,
  and it alone, the reading decided when S-0039 was ordered: no other write of
  a record is held to `main`.
- `[development] parallel` is how many work items are started at once, a
  whole number of 1 or more. It has no default, decided when S-0044 was
  ordered: left out, nothing limits the started work items. It is a key of
  the development, so it limits nothing with the development off, where it is
  held as written. On the trunk it is 1, left out or written 1, and a number
  above 1 is refused naming both keys, with the line `development.parallel is
  2 while development.mode is trunk: the trunk holds one started work item at
  a time`.
- `[limits] started` is the most work items in the state started at once, a
  blocked one not counted, read with the development on or off; `[limits]
  agent` is the most work items in progress one agent holds, one number for
  every agent. `started` left out is 3 where `development.parallel` is not
  set, else no limit from this key, and `all` lifts it; `agent` has no default
  (S-0358). A start is checked against both, after
  `development.parallel`, the start of a Feature and the next work item a
  completion starts too, and a hand against `limits.agent`. The refusal is one
  line, exit 2, nothing written: `S-0003 cannot start: limits.started = 2,
  started already: S-0001, S-0002` and `S-0002 cannot be handed to sonnet-a1:
  limits.agent = 1, held already: S-0001`. An unblock is not checked, and
  `fgraph status` and `fgraph watch` count what can start
  by `development.parallel` and `limits.started`, a blocked work item not
  counted, and never read `limits.agent` (S-0205). The model is `Limits` of
  `src/flowgraph/record/limits.py` and the checks are
  `src/flowgraph/development/limits.py` (S-0191).
- With the development on and `parallel` set, the start of a work item in
  Backlog is refused with exit 2, nothing written and no branch made, when
  that many work items are started already. The refusal names the key,
  `development.parallel`, its number and each started work item. The started
  work items are those of every kind, read as `fgraph status` reads them: a
  started work item is the one its worktree holds. Those under a Feature are
  counted among them, and so are those blocked (S-0138): a blocked work item
  is started still, and the refusal names it among those `started already`.
  A started or blocked work item removed is not counted any more, so the
  start it held back is taken (S-0148).
- A start is refused, exit 2, nothing written and no branch made, when its Tasks
  name a file the Tasks of a started work item name too, whatever its folder
  (S-0168, B-0129). The line is `S-0002 cannot start: its
  Tasks name src/a.py, which the Tasks of S-0001, started, name too: land S-0001
  first, or name src/a.py after Read only: in a Task that does not change it`.
  A name that no Task changes is named after the `Read only:` mark of a Task
  description, in either Task, and the start then passes (B-0246). A word is a file by `path_words` of `named_files.py`, read up to the
  words `Out of bounds:` alone, kept when it holds a slash (no `://`) or is a name
  with an extension, and it is not under a path of `development.shared_paths`.
  A dotted key of the configuration, as `delivery.push`, names no file (B-0226):
  two work items that name one hold no start for it, and a file both name beside
  it is held as any file is. The words `Read only:` end a text the same way, for
  a file a Task cites and does not change, so such a file is held by no start (B-0195);
  a word ending in a slash names no file at start, so the start judge holds two
  work items apart only by a file both name (B-0087); the commit scope gate still
  reads such a word as the files under it. A file under a shared path
  (`README.md, docs/` by default, `development.shared_paths`) refuses nothing,
  the developer's decision of 2026-11-30: every pair of work items names them,
  and each merged cleanly; every other file serializes. A
  completed Task and a work item in Backlog hold none; a started or a blocked
  work item holds the files of its Tasks not completed. The check is
  `check_files_free` of `src/flowgraph/development/overlap.py`, after
  `check_parallel` among the checks of a start of `parser/checks.py`.
  The start of a Feature takes the same check on its first work item, through
  `check_feature_files_free` of `src/flowgraph/development/overlap.py` (S-0207),
  refused as the start of a work item is when that work item names a file
  outside the shared paths that a started work item names.
  The start of a Feature, which starts one work item, is refused the same
  way, naming the Feature (Persistence). `fgraph status` counts as able to
  start now only as many work items as `parallel` and `limits.started` leave places for (Order).
- The start of a Task is neither counted nor limited by `parallel`: a work
  item has one started Task at a time whatever the key. A work item that is
  not in Backlog is left to the start, which refuses it for its own state.
- `[development] merge` names how a landing merges, one of four words:
  `merge-commit`, `squash`, `fast-forward` or `pull-request`, the reading of
  the developer's request for merging strategies taken when S-0043 was
  ordered. Left out it is `merge-commit`, the one merge a landing made before
  the key, so a record that names none lands as it did. It is a key of the
  development, so it says nothing with the development off, where it is held
  as written. `pull-request` leaves the merge to a pull request on the host of
  the remote (S-0097).
- What `main` gains by each: by `merge-commit` one merge commit of the
  branch, with two parents; by `squash` one commit of its own alone that
  holds the work of the branch, with one parent, so `main` holds none of the
  commits of the branch; by `fast-forward` no new commit, `main` moved to the
  tip of the branch; by `pull-request` nothing from the landing itself.
  `--message` words the commit a `merge-commit` or a `squash` makes and is
  needed by both; a `fast-forward` or a `pull-request` makes none to word and
  is refused with one. Both refusals exit 2 naming the option and the key,
  `development.merge`, before any git step.
- The way of merging is a closed set in the model (`Merge`,
  `src/flowgraph/record/layers.py`), and a landing is built from it with its message
  as one of four values -- `MergeCommit` and `Squash`, each with the
  message, and `FastForward` and `PullRequest`, with none
  (`src/flowgraph/development/way.py`) -- so a fast-forward with a message and a
  commit without one cannot be built.
- `[development] gate` names one command of the record, a command line run
  at a landing. It is the reading, decided when S-0042 was ordered, of the
  developer's words of 2026-11-21 on starting a work item, "checks if
  criteria are met before closing": one gate of the record, on top of the
  rule that every Task is completed. It is apart from the check of a
  Task, which the complete of that Task runs (S-0089), and the Given / When /
  Then of the work item is neither run nor confirmed. It has no default: left out, a landing runs no gate. It is a
  key of the development, so it gates nothing with the development off,
  where it is held as written.
- `development.driver` names who drives the development, `developer` by default
  or `agent`: the enum `Driver` (`src/flowgraph/record/layers.py`), a value of the
  development and held as written with it off. `fgraph goal` (S-0117) and the
  planned rule (S-0129) read it. With the development on and the driver
  `agent`, the start of a work item in Backlog that holds a Task and no
  complexity is refused with exit 2, nothing written: `S-0002 has no complexity
  to start with: set it with fgraph amend S-0002 --complexity low, medium or
  high`. Which model a complexity maps to stays outside fgraph.
- `[development] branch_max` is an age, a whole number of days of 1 or more
  written with d, as `"1d"` (S-0098). It has no default: left out, nothing is
  said. With the development on, by a branch, `fgraph status` and each frame of
  `fgraph watch` say, on a line of its own below the line of a work item in InProgress,
  started or blocked, alone or under its Feature, under its id and before a block,
  `its branch is older than 1d` once more than that many days have passed since its start. The age is read from the
  started time of the record at each listing and kept in no file. It is said and
  never refused -- no start, no Task and no landing is held -- the reading taken
  when S-0098 was ordered, the note of F-0012 naming the key alone; board 1
  warned on the oldest commit of the branch that main lacks, read from git,
  which is not taken. It says nothing with the development off, on the trunk and
  for a work item in any other bucket, and the JSON document of status does not
  list it. A value that is no age is refused with the line
  `development.branch_max is "soon": it takes a whole number of days of 1 or
  more, as 1d`. The model is `MaxDays`, `NoMax` and `BranchMax` of
  `src/flowgraph/record/layers.py`, the marking `aged` of
  `src/flowgraph/development/branch_age.py`.
- `[development] approver` names who approves a landing: `agent` by default, or
  `developer` (the enum `Approver` of `src/flowgraph/record/layers.py`). Under
  agent a landing is taken as before. Under developer, with the development on,
  `fgraph land` of a work item exits 2 before any git step, nothing merged and
  nothing written, with the line `S-0001 cannot land: development.approver =
  developer, the landing waits for the developer -- run fgraph land S-0001
  --approved once the developer approves it`. `--approved` is how fgraph is told:
  the flag is the word of the developer, given by whoever runs the command on
  that word, and nothing of it is kept in the record -- the reading taken when
  S-0099 was ordered, the note of F-0012 naming the key alone. Every run of
  `fgraph land` is held, the first run of a landing through a pull request among
  them (S-0097); `fgraph complete` is no landing and is not held. The key says
  nothing with the development off and on the trunk, where a landing is refused
  in its own words; the flag given under agent changes nothing. The model is
  `Approver` of `src/flowgraph/record/layers.py`, the hold `check_approved` of
  `src/flowgraph/development/approval.py`.
- `fgraph land` runs the gate through the shell at the top of the work tree
  of `main`, once the work of the branch is merged there, the merge held
  uncommitted, and before the landing is committed or the work item
  completed: the gate checks the tree `main` will have. The Tasks completed
  stay the first rule of a landing: the work item is checked to complete
  first, and a gate is not run for one that cannot. The output of the gate
  is written as the gate wrote it, never captured.
- A gate that exits with another status than 0 leaves `main` where it was,
  whatever the way of merging: the merge held is dropped, and the work item,
  its branch and its worktree are as they were. The landing is refused with
  exit 2 naming the key, `development.gate`, the command as the file writes
  it and its status. A gate that passes lands as a landing without one.
- The gate is a value or none in the model (`Gate`, a `Gated` command or
  `Ungated`, `src/flowgraph/record/layers.py`), never an empty text with a meaning.
  Running it is an effect (`src/flowgraph/development/gate.py`): `run()` takes it as a
  callable, `RunGate`, and `main()` binds the adapter `run_relayed`
  (`src/flowgraph/development/relay.py`), which runs the command line through
  the shell and prints its output on through the writes of the run, so a
  reader that has closed does not end it, and it ends with the command, not
  with a process left behind; a stream that is a terminal or a file is left
  to the command, and when fgraph is read through a pipe a process left
  behind gets a broken pipe when it prints later, so it must write to a file
  of its own.
  `fgraph mcp` keeps `run_gate`. The default of `run()` runs no gate: a
  run that lands under one is given its runner.
- `[delivery] push` pushes `main` at a landing, twice, `true` or `false`. It is
  `false` by default, as S-0090 states it: a record that names
  none pushes nothing, as a landing did before the key. It is a step of a
  landing, so it pushes nothing with the development off, where it is held as
  written and the landing is refused naming `development.enabled`. In the
  model it is a value of its own layer (`Delivery`,
  `src/flowgraph/record/layers.py`); the push is an effect, one more step of
  the git adapter (`push`, `src/flowgraph/development/git.py`), bound by
  `open_git`, so the core decides when it runs and never calls git itself.
  The same key pushes the tag `fgraph release` makes (below), with the
  development on or off, since a release is no step of a landing.
- `[delivery] tag` tags `main` at a landing, `feature-close`, `close` or
  `none`: the close of a Feature alone, that and a work item that stands alone
  (S-0123), or never. It is `none` by default, as S-0092 states it: a record
  that names none tags nothing, as a landing did before the key; any other word
  is refused naming the three. It is a step of a landing, so it tags nothing
  with the development off, where it is held as written. In the model it is a
  value of the delivery layer (`TagAt`, `src/flowgraph/record/layers.py`);
  the landing decides from it, from whether the work item stands alone and
  from whether its completion completes a Feature (`tags_landing`,
  `src/flowgraph/development/release_tag.py`), a pure function of the three.
- `fgraph complete` of a started Task that holds a check runs it, answering S-0089:
  through the shell, in the worktree of the work item of the Task (the directory
  `fgraph` runs in when the item has none), before anything is written. Its
  output is written as the check wrote it, never captured. A status other than
  0 refuses the complete with exit 2 and one line naming the Task, the command
  and the status, `T-0001 cannot complete: its check "make test" exited with
  status 2`: nothing is written, no commit is made, and the Task stays
  started. A status of 0 completes the Task as before, and so does a Task that
  holds no check. The complete of a work item or of a Feature and `fgraph land`
  run no check of a Task. Running it is an effect
  (`src/flowgraph/development/task_run.py`): `run()` takes the runner as a
  callable, `RunGate`, `run_check`, and `main()` binds `run_relayed` to it, as
  it does for the gate (`fgraph mcp` binds `run_gate`); the
  decision from its status is the core's (`check_task_passes`,
  `src/flowgraph/development/task_check.py`). The default of `run()` runs no
  check: a run that completes a Task that holds one is given its runner, and
  the default raises, a contract as that of the gate (U-0023), so no run
  passes a check it did not run.
  The complete then runs a RedFirst check once more, answering B-0047 by the
  rule of the developer of 2026-11-27: at the parent of the first commit on
  the branch whose subject cites the Task, as `fgraph commit` writes it
  (`feat: ... (S-0001, T-0001)`), or, when no commit cites the Task, at the parent
  of the commit given, checked out detached in a worktree of its
  own that it removes after, even when the check raises; the files under
  `development.test_paths` (`tests/` by default) are those of the commit given,
  not of the parent (B-0122). Where the check
  exits 0 there the complete is refused with exit 2 and one line,
  `T-0001 cannot complete: its check "make test" exits 0 before its first
  work commit SHA -- nothing is written; if it is a guard, remove T-0001 and
  add it again with fgraph add task --guard`, naming the way out; nothing is
  written and the Task stays started. Its check exits 0 before its first work commit
  is the one case refused: a check that fails at the parent for any reason
  counts as red. Before is that parent, so a record commit (`fgraph: ... in
  the record`) and a merge of main, which cite no Task, do not move it; the
  history is read first-parent from the commit given. No proof is run for a
  Guard or a NoCheck (S-0190), a complete with no commit or with a text that
  is no sha, the development off, or work no commit subject cites, as work
  committed by hand. The run is silent: `check_task_red` runs the check through
  `run_red`, which `run_quiet` of `src/flowgraph/development/gate.py` fills, its
  input, output and error output all the null device. The effect is `first_parent_subjects` and
  `checked_out_at` of `src/flowgraph/development/before_git.py`, two steps of
  `WorkTree`; the decision is `check_task_red` of
  `src/flowgraph/development/task_red.py`, and the cited ids are `CITED` of
  `src/flowgraph/development/commit_task.py`.
  Last, `check_task_lint` of `src/flowgraph/development/task_lint.py` (B-0127) runs
  `development.lint`, when set with the development on, through the shell in the top of the work tree with
  the files the commit changed outside the record, and that still exist, written by `shlex.join` in
  place of `{files}` where the value holds it, else appended; a
  non-zero status refuses the complete with exit 2 and the line `T-0001 cannot complete:
  development.lint = "CMD" exited with status N`, then the last 10 lines of its output, the Task staying
  started. The run is `run_lint`, which captures the output and error output; a key unset or a commit with
  no such file runs nothing.
- `[git] commit` turns the commits of the record off. It is on by default,
  the reading of S-0040, off until set shown and not taken: inside a git work
  tree that does not ignore the record `fgraph` commits every write of it, as
  the git steps below state.
- With `commit = false` no write of the record is committed: `add`, `amend`,
  `remove`, `reorder`, `start`, `block`, `unblock`, `complete` and `config
  set` leave their files changed in the work tree, without a commit and
  without a warning, as the write of a record git ignores. Committing them is
  the developer's. The start of a work item is still held to `main`.
- The layers build on each other, decided with S-0040: the branch of a work
  item carries its record, so the development needs the commits. A
  `config.toml` that sets `[development] enabled = true` with `[git] commit =
  false` is refused with exit 2 naming both keys, `development.enabled` and
  `git.commit`. A record git ignores keeps its own rule, unchanged: its
  writes make no commit and, with the development on, its start still
  branches.
- A `config.toml` that holds a table or a key the configuration does not
  have, a value of another type than its key takes, a `parallel` below 1 or
  no whole number, a `merge` that is none of its four words, a `gate` that
  is empty, blank or no text, or no TOML, is refused with exit 2 naming the
  file and the key, whatever the command. The help option needs no record
  and reads none.
- The configuration is read at the edge into a value of the model
  (`src/flowgraph/record/config.py`). Reading it is an effect: `run()` takes it as a
  callable, the defaults when none is given, and `main()` reads the file.
- The keys built are the ones `fgraph config show` lists, in its order:
  `git.commit`, `development.enabled`, `development.parallel`,
  `development.merge`, `development.gate`, `development.driver`,
  `development.mode`, `development.branch_max`, `development.approver`,
  `development.test_paths`, `development.shared_paths`, `development.lint`, `about.regions`,
  `delivery.push`, `delivery.tag`, `delivery.bump`, `delivery.install`, `delivery.install_at`, `delivery.main`, `delivery.approver`, `limits.started`, `limits.agent`, `archive.board`, `status.backlog`,
  `status.in-progress`, `status.completed`, `status.removed`, `status.risks`, `status.inbox`,
  `status.outside`, `watch.buckets`, `time.zone`, `tracker.name` and the six `tracker.type-KIND`, the four `tracker.state-BUCKET`, `tracker.state-backlog-also`, `tracker.state-in-progress-also`, `tracker.state-completed-also` and `tracker.state-removed-also` (each none unless set: the further states read as that bucket), the six `tracker.tag-KIND`, `tracker.tag-blocked` (by default `blocked`), `tracker.tag-new` (by default `fgraph`), `tracker.area`, `tracker.iteration`, `tracker.organization`, `tracker.project`, `tracker.token-file`, `tracker.resolution-text` (by default `ask`), `tracker.team`, each named dotted, its
  table and its key. The record of flowgraph holds
  `[development] enabled = true`, no `parallel`, no `merge` and no `gate`.
- The configuration is shown and set through `fgraph config`, the reading of
  S-0045, so the file is no longer written by hand.
- `fgraph config show` lists every key, dotted, with its value, one a line,
  `<key> = <value>`. The value is written as the file writes it: `true`, `2`,
  `"squash"`, `"make check"`. A key the file leaves out is listed at its
  default, so a record without the file lists the default of each key.
- A key that holds no value -- `parallel` without a limit, `gate` without a
  command -- is listed as `none`, chosen when S-0045 was built. `none` is no
  value of the file, so the gate `"none"`, listed in its quotes, is not
  mistaken for it.
- `fgraph config set KEY VALUE` writes that one key into `config.toml` and
  keeps the others; a record without the file gains it. VALUE arrives as a
  text and is read by what its key takes, never guessed from the text:
  `true` or `false` for `git.commit` and `development.enabled`, a whole
  number for `development.parallel`, the text itself for `development.merge`
  and `development.gate`. So `fgraph config set development.gate true` names
  the command `true`. A text that names no value of its key stays a text,
  which the configuration refuses. The value none is refused for a key of free
  text, such as `tracker.area`, since none is how a key that is not set is shown;
  `fgraph config unset tracker.area` clears it. A key that holds none as one of
  its own words, `delivery.tag`, is set as before.
- `archive.board` holds the path of the `.board/` of board 1 the record points
  at, a text read as it is; it is `none` when left out, and a blank is refused
  with `archive.board is "": it takes a path`.
- Two tables hold the lines and the buckets of a listing, read in
  `src/flowgraph/record/listing.py` and mapped to the frame in
  `src/flowgraph/status/tops.py` and `buckets.py`. `[status]` holds
  `backlog`, `in-progress`, `completed` and `removed`, each a whole number of
  1 or more, or the text `all`, left out 1, `all`, 5 and 5; one that is neither
  is refused with `status.backlog is 0: it takes a count of lines of 1 or more,
  or all`. `[watch]` holds `buckets`, the buckets to show separated by commas,
  left out the four; a value that is no text, no bucket or a bucket twice is
  refused with `watch.buckets is "backlog, done": it takes the buckets to show,
  among backlog, in-progress, completed and removed, separated by commas`. The
  buckets are kept in the order of the flow whatever the order written.
- The whole file is read back through the constructor of the configuration
  before it replaces the one in the record (`write_settings`,
  `src/flowgraph/record/config.py`). A key the configuration does not have, a value
  the key does not take and the development turned on with the commits off
  are refused with exit 2 naming the key, nothing written: the file is as it
  was, and a record without one is left without. The refusal names no file,
  since the file is not at fault.
- A set is a write of the record as any other: journaled by the store,
  committed alone as the git steps below state, put back when git refuses
  the commit, and committed whenever the file
  differs from the commit of main, also when the key already holds the value
  given, with no commit when the file equals it.
- Whether a set is committed is read from the configuration it leaves, not
  from the one it found, chosen when S-0045 was built. A set that turns the
  commits off is left uncommitted, as every write after it; a set that turns
  them on is committed, with whatever the file held uncommitted. So `fgraph`
  never commits a `config.toml` that turns its commits off.
- On the branch of a work item a set is refused, as the scope of the branch
  states below: `config.toml` is no file of the work item. In any other work
  tree it is written, held to `main` no more than any write but the start of
  a work item. `fgraph config show` writes nothing and runs anywhere.
- A key is taken back to its default by `fgraph config unset KEY`
  (`unset_setting`, `src/flowgraph/across/record_setting.py`): it removes the key
  from `config.toml`, and a table left with no key with it, so the key reads
  as its default, and says `unset development.gate = none`, the key with the
  value it is back to. `development.parallel` and `development.gate` have no
  default to set: unset they are `none` again, which no set writes. A key the
  configuration does not have is refused with exit 2 naming it, nothing
  written. An unset is a write of the record as a set is, committed under
  `fgraph: unset development.gate in the record`. Setting the default of a key
  that has one takes it back too, and writes the key into the file.
- A set writes the file whole from its keys, so a comment written in it is
  not kept. A `config.toml` that is refused is refused by `fgraph config`
  too, as by every command: it is mended in the file.
- In the model the keys a file writes are its settings (`Settings`,
  `src/flowgraph/record/config.py`): plain data by table, a key left out left out,
  apart from the configuration, which holds a value for every key. A set
  loads the settings whole, sets one key by a function that returns them and
  saves them whole (`src/flowgraph/across/record_setting.py`), where each key is listed
  once with what it takes and the value a configuration holds under it.

Who writes what with the development on, so that two branches never change
the same file or hand out the same number. With it off no work item has a
branch: every write is made in the checkout, the start of a work item alone
held to `main`, and there is no landing. A call of a tool of fgraph mcp is
written as its command run in the directory it names:

| Write | Where |
|---|---|
| add a work item | `main` |
| add a Feature | `main` |
| add a Task to a work item in Backlog | `main` |
| amend a Task of a work item in Backlog | `main` |
| reorder the Backlog | `main` |
| amend a work item in Backlog | `main` |
| amend a Feature in Backlog | `main` |
| amend a started work item, with its deviation | its branch |
| amend a started Feature, with its deviation | `main` |
| remove a work item in Backlog | `main` |
| remove a started or blocked work item | `main`: read from its worktree, its branch and worktree removed or left (S-0148) |
| remove a Feature in Backlog, with its work items | `main` |
| remove a started or blocked Feature, with its work items in Backlog | `main` |
| block and unblock a started Feature | `main`: an unblock that starts the next work item commits both and makes the branch of that one |
| set or unset a key of the configuration | `main` |
| start a work item | `main`: `fgraph` commits it and makes its branch |
| start a Feature | `main`: `fgraph` commits it with its first work item and makes the branch of that one |
| add a Task to a started work item | its branch |
| amend a Task in Backlog of a started work item | its branch |
| amend a started or blocked Task, with its deviation | its branch |
| start, block, unblock, complete and remove its Tasks | its branch |
| hand a started work item to an agent | its branch: `fgraph hand` in its worktree, or from `main` with `--dir` on the record of that worktree |
| block and unblock a started work item | its branch: `fgraph block` and `fgraph unblock` in its worktree, or from `main` with `--dir` on the record of that worktree |
| note a progress line on a started work item or on a Task of it | its branch: in its worktree, or from `main` with `--dir` on the record of that worktree |
| land the work item | `main`: `fgraph land` merges its branch and completes it |
| complete the work item | `main`, after a merge made by hand |
| complete a Feature | `main`: with its last work item, by its landing or its complete, or by `fgraph complete F-0001` once each work item of it is completed or removed |
| start the next work item of a Feature | `main`: with the completion of the one before, by its landing or its complete; `fgraph` commits both and makes the branch of the next one |

A write is made alone (B-0035): every command that writes takes the lock of
its record before it reads and holds it through its commit, so two `fgraph`
run at one time never read the same ids or write the same file. Before it, on
2026-11-24, two `fgraph add story` run at one time both printed `added
S-0006` and one Story was lost. The lock is `flock` on the directory of the
record itself, so no file is added and git sees nothing. It is that of one
copy of the record, so the worktree of a work item has its own and an agent
there never waits for `main`. A write that finds it taken tries for ten
seconds, then exits 2 with the line below, nothing written, and is run again:

```sh
# fgraph: error: /src/project/.fgraph is being written by another fgraph: run the command again
```

One write takes one lock more: the add of a Task in the worktree of a work item
takes the lock of the record of `main` first, then its own, through
`lock_across` of `src/flowgraph/development/worktrees.py`, so
two adds at one time in two worktrees are given two ids, or one is refused as a
record being written (S-0166, on the answer of Q-0003). Before it, the two
worktrees each held their own lock and the two adds gave one id in 12 of 20
rounds. On `main`, and where there is no record of `main`, the lock is its own
alone, and every other write takes the lock it took before.

The views take none: `status`, `watch`, `show`, `about`, `brief`,
`knowledge`, `terms`, `graph`, `goal`, `scope` and `mcp`, which writes nothing itself, the `READS` of
`src/flowgraph/parser/locked.py`, and `config show`; every other command,
and one added later until it is listed there, takes it. A landing holds it
through its gate, so another write of `main` waits or is refused meanwhile,
and a gate or a check of a Task that itself writes the record it is run for
is refused the same way. Linux and macOS alone. The lock is `lock_files` of
`src/flowgraph/record/lock.py`, an effect `run()` takes as the callable
`lock_record`, none by default.

The remove of a Task is one commit of the branch of its work item, written in
its worktree; on `main` it is refused, `S-0001 is started: its Tasks are
written in its worktree, <path>` (S-0147). A Task added in the worktree after
the start is not in the copy of `main`, so its remove there is answered `no
Task T-0002 in the record`, as B-0032 records for block and unblock.

The branch a work item owns may change and append within its scope, through
`fgraph`: the developer's rule of 2026-11-21. `fgraph` holds the side of the
branch:

- The branch of a work item is the one named `wi/<id>-<slug>`. In a work tree
  on it `fgraph` writes the file of that work item alone.
- Refused there with exit 2, nothing written: a Task added to another work
  item, a Task of another work item started or completed, a work item added,
  a reorder of the Backlog, whose queue is no file of the work item, and a
  set of the configuration, whose `config.toml` is none either. The refusal
  names the work item the branch owns.
- The work item itself is never completed there: a work item completes on
  `main` alone (B-0014, above), so its completion run on its branch is
  refused as on any branch but `main`, and the next work item of its Feature
  is started on `main` by that completion or by its landing.
- A work tree on any other branch, and a record outside a git work tree,
  write as before.

A work item starts on `main` alone, the developer's decision of 2026-11-21:

- The start of a work item is refused with exit 2, nothing written and no
  branch made, unless the work tree it runs in is on `main`. The refusal
  names the branch that work tree is on and, when the repository has one, the
  work tree that is on `main`, where the start is made.
- The start of a Task is not checked against `main`, and neither is a record
  outside a git work tree.
- The start of a Feature starts its first work item, so it is held to `main`
  as the start of that work item is, and refused the same way, naming the
  Feature.

`fgraph` holds the side of `main` too, under the principle the developer
agreed on 2026-11-21 that `fgraph` owns the record, its rituals and its rules:

- A Task write of a started work item -- a Task added, started or completed --
  is taken in the worktree of that work item. In a work tree on any branch
  that no work item owns, `main` among them, it is refused with exit 2,
  nothing written, and the refusal names that worktree. The block and the
  unblock of a Task are refused there too (B-0032), by a check that runs
  before the copy of that work tree is read, so the answer is the worktree
  and not what a stale copy says of the Task (before B-0032 the copy of
  `main` answered `T-0001 is in Backlog: start it first`, `T-0001 is not
  blocked` or `no Task T-0002 in the record`). It holds for a Task in any
  state and for one added in the worktree after the start, with the line
  `S-0001 is started: its Tasks are written in its worktree, <path>`.
- The start, the complete and the landing of the work item itself stay on
  `main`.
- A started work item whose branch is checked out in no worktree, and a
  record outside a git work tree, are written as before.
- `fgraph status` on `main` reads a started work item where its Tasks are
  written, the developer's decision of 2026-11-21: its row is the one the
  worktree of its branch `wi/<id>-*` holds, the file at the same path inside
  it, as it is, committed or not, as the Task ids are read. So the progress
  and the Task being worked that status lists are current before the landing.
  A started work item without such a worktree, a record outside a git work
  tree and a record git ignores are read from the record itself. Run in a
  work tree on the branch of a work item, status and watch list the record
  of main, its queue, its Features, its configuration and every row, each
  started work item read from its own worktree as on main, so every work
  tree lists the same frame, the marks and the JSON too: the developer's
  decision of 2026-11-23, S-0141, amending the rule of S-0035. With no work
  tree on main, outside a git work tree and for a record git ignores they
  read the record of that work tree; fgraph show, every other read and every
  write stay with the record of that work tree. Every read of the rows goes
  this way, so the bucket of a Feature does too.
- `fgraph show` of a started work item on `main` reads it there too, as
  status does: the work item it shows, with the bucket and the commit of each
  Task, is the one the worktree of its branch `wi/<id>-*` holds, the same
  file read the same way. A work item that is not started, a started one
  without such a worktree, a record outside a git work tree and a record git
  ignores are shown from the record itself. Run in a work tree on the branch
  of a work item, show reads the record of that work tree and no other. The
  show of a Feature lists its work items from the rows, so it reads them
  there as status does.
- The block and the unblock of a started work item are written where its
  Tasks are (S-0138), as `fgraph hand` is: in its worktree, or from `main`
  with `--dir` on the record of that worktree, one commit of its branch. Run
  on `main` the block is refused naming the worktree, `S-0001 is started:
  its Tasks are written in its worktree, <path>`, nothing written. `main`
  keeps the file as started, and status and show on `main` read the row from
  the worktree, so they list it blocked. The unblock run on `main` answers
  from the copy of `main`: that copy holds it started, and the unblock is
  refused, `S-0001 is not blocked`. The unblock of a Task names the worktree
  since B-0032, as its block does. A worktree
  on code older than S-0138 refuses a file that holds `state = "blocked"`.

The git steps `fgraph` takes, decided by the developer on 2026-11-21:

- `fgraph` commits every write of the record, when the record is inside a git
  work tree and its configuration leaves `[git] commit` on: `add`, `amend`,
  `remove`, `reorder`, `start`, `hand`, `block`, `unblock`, `complete` and
  `config set`. The commit holds the files of the record the write changed, alone;
  whatever else is staged or changed stays as it was and out of the commit.
- The commit is worded by `fgraph`, `fgraph: <write> <id> in the record`, a
  set of the configuration under its key. A commit that changes only files of the
  record is typed `fgraph`, a fixed type with no key of the configuration, in
  place of the `chore` its message is built with; the commit of a Task, the merge
  of main and the bump keep the type they are given, and commits already made
  keep `chore`:

  | Write | Message |
  |---|---|
  | add a work item | `fgraph: add S-0001 in the record` |
  | add a Feature | `fgraph: add F-0001 in the record` |
  | add a Task | `fgraph: add T-0001 of S-0001 in the record` |
  | amend | `fgraph: amend S-0001 in the record`, `fgraph: amend F-0001 in the record` for a Feature, `fgraph: amend T-0001 of S-0001 in the record` for a Task |
  | reorder | `fgraph: reorder S-0002 before S-0001 in the record`, `fgraph: reorder F-0001 before S-0001 in the record` |
  | start | `fgraph: start S-0001 in the record`, `fgraph: start T-0001 of S-0001 in the record`, `fgraph: start F-0001 in the record` for a Feature and its first work item |
  | hand | `fgraph: hand S-0001 to opus-b2 in the record` |
  | block | `fgraph: block S-0001 in the record` for a work item, `fgraph: block T-0001 of S-0001 in the record`, `fgraph: block F-0001 in the record` for a Feature |
  | unblock | `fgraph: unblock S-0001 in the record` for a work item, `fgraph: unblock T-0001 of S-0001 in the record`, `fgraph: unblock F-0001 in the record` for a Feature, `fgraph: unblock F-0001 and start S-0002 in the record` for a Feature and the next work item its unblock starts |
  | remove | `fgraph: remove S-0001 in the record`, `fgraph: remove T-0001 of S-0001 in the record` for a Task, `fgraph: remove F-0001 in the record` for a Feature and its work items |
  | complete | `fgraph: complete S-0001 in the record`, `fgraph: complete T-0001 of S-0001 in the record`, `fgraph: complete S-0002 and F-0001 in the record` for a work item and the Feature it completes, `fgraph: complete S-0001 and start S-0002 in the record` for a work item and the next one of its Feature, `fgraph: complete F-0001 in the record` for a Feature left with every work item completed or removed |
  | set a key of the configuration | `fgraph: set development.enabled in the record` |
  | unset a key of the configuration | `fgraph: unset development.gate in the record` |

- A write that leaves its file as it was makes no commit. With the
  development on, completing a Task names the commit of its work, so the
  commit of the record follows it.
- With the development on and the mode `branch`, a start of a work item then
  checks out the branch `wi/<id>-<slug>` at its commit in a new worktree,
  `<parent>/<checkout name>.worktrees/<id>-<slug>`. The slug is given with
  `--slug`, else it is the first four words of the title, lower-cased and kept
  to their letters and digits. With the development off, and on the trunk, the
  start ends at its commit. A start whose branch `wi/<id>-<slug>` is there already is refused
  with exit 2 before anything is written, so the work item stays in Backlog,
  `S-0001 cannot start: the branch wi/S-0001-<slug> is there already -- delete it or give another --slug`;
  it holds for a Feature by the branch of its first work item. The developer deletes the branch or gives another `--slug`: the
  start takes over no branch that is there, the developer's decision of
  2026-11-23 (B-0027).
- Outside a git work tree a write is made as before, without a commit and
  without a warning; only a start of a work item with the development on
  warns, that no branch was made. A write refused makes no commit and no
  branch.
- A record git ignores is written without a commit, the developer's decision of
  2026-11-21, narrowed by the decision of 2026-11-30 on B-0043. The record is
  ignored when a rule git reads names its directory, whether or not git still
  tracks a file of it. When the rule names the record itself (its name or its
  path from the top, with or without a leading or a trailing slash), the write
  is without a warning. When it does not, as `*` with `!.gitignore`, every
  write, `fgraph init` included, says on the error output
  `fgraph: warning: nothing committed: <record>` followed by
  `is ignored by git by the rule <pattern> of <source>:<line>`; the rule is read by
  `git check-ignore -v` (`src/flowgraph/development/ignore_git.py`). With
  `git.commit = false` nothing is warned, whatever the rule.
- A record whose configuration holds `[git] commit = false` is written the
  same way, without a commit and without a warning: every write takes the
  path of a record git ignores. Its start makes no branch, since its
  configuration cannot turn the development on.
- With the development on, the start of a work item on an ignored record
  still makes its branch, as the developer ordered on 2026-11-21 after its
  first slice made none: the start is written with no commit, is held to
  `main` as any start, and checks out `wi/<id>-<slug>` in its worktree at the
  commit `main` is on. Git checks an ignored directory out in no worktree, so
  the record stays in the checkout of `main` alone: the Tasks of the started
  work item are written there, no branch scopes the writes, and the Task ids
  are those of the record alone. `fgraph land` lands it as any other,
  completing the work item with no commit of the record. A worktree git
  refuses leaves the start written.
- A git step refused exits 2 naming the command: a commit refused puts every
  file the write changed back as it was, a worktree refused for another cause
  than a branch there leaves the start committed.
- `fgraph sync` (S-0150) takes the place of `board sync-main` of board 1. Run
  in the worktree of a started work item, with the development on, it merges
  `main` into its branch. `main` is `refs/heads/main` as the repository holds
  it: nothing is fetched. The merge is `git merge --no-ff`, so one merge commit,
  `chore: merge main into <branch>`, even where a fast-forward would do; a
  branch that holds `main` already says so and makes none. A conflict is
  aborted with `git merge --abort` after its files are read, and since a
  changed tracked file is refused first, the abort leaves the work tree as it
  was: `main does not merge into <branch>: conflict in <files>`. `fgraph land` of the branch on that conflict is refused the same way, as `<ID> cannot land: main and <branch> conflict in <files> -- nothing is merged; run fgraph sync in its worktree`, its merge aborted, main left as it was (B-0065). The record
  merges as any file: `main` alone writes the queue, the Features, the terms,
  the configuration and the other work items, and the branch alone writes the
  file of its work item (the scope of a branch), so no file of `.fgraph/` is
  changed on both sides unless one was edited by hand or the work item was
  completed on `main` by hand while its branch lived -- then it is a conflict
  as any other, named and aborted, and fgraph derives nothing. The steps are in
  `src/flowgraph/development/sync_git.py`, called by name and not bound by
  `open_git`; the work item is the one the branch names, its state is not read;
  in a record git ignores the worktree holds no `.fgraph/`, so the command
  finds no record there and the merge is git's.
- With the development on, `fgraph land` lands a started work item, run in
  the checkout of `main`. It merges the branch `wi/<id>-*` into `main` as a
  merge of its own, held uncommitted; commits it under the message the
  developer gives with `--message`; completes the work item at the short sha
  of that commit, with the commit of the record, `fgraph: complete <id> in the
  record`; then removes the worktree of the branch and the branch. It says
  `landed <id> at <sha>`, then `run: <when> -> <then>` for a Story or an Upkeep,
  one `run: <when> -> <invariant>` per invariant or `run: <when> with <input> -> <output>`
  per case for one stated in invariants or cases, `run: <expected>` for a Bug and
  nothing for a Spike, worded by `run_line` of
  `src/flowgraph/criterion/run.py` and printed before every other line of the
  landing; it takes the place of the `run:` line of `board land` of board 1
  (S-0151). After the `run:` lines it prints one line
  `governed: <ref> governs <path>, keep it or replace it: <first sentence>` for each live
  standing decision and each path it governs that the landing changed, those noted on the landed
  work item left out, read by `flowgraph.command.land_governed` (S-0330); a file the branch
  renamed counts by both its paths, so a decision on the old one is named too (B-0213). These are
  the steps of
  a landing by `merge-commit`. The landing of the last work item
  of a started Feature completes the Feature in that commit of the record,
  by any way of merging (above). The landing of any other starts the next
  work item of the Feature in that commit, and checks its branch out at it,
  in its worktree, once the worktree and the branch landed are removed
  (above).
- Every way of merging holds that same merge uncommitted first: the record
  of the branch is then in the checkout of `main`, where the work item is
  checked to complete before `main` moves. A `squash` commits the merge held
  as one commit of `main` alone, under the message, and removes the branch
  as an unmerged one, a step of its own, since `main` holds none of its
  commits. A `fast-forward` cannot be held: the merge held is dropped once
  checked, then `main` is moved to the tip of the branch, and the branch is
  removed as a merged one. Either completes the work item at the short sha
  of the commit `main` is then on, with the commit of the record.
- By `pull-request` the merge held is checked -- the work item completes, the
  gate passes -- and dropped; the branch is pushed under its own name to the
  remote `main` tracks (`requested`, `src/flowgraph/development/delivery.py`)
  and the landing says its three lines, then exits 0 with `main`, the record,
  the worktree and the branch as they were:

  ```text
  pushed <branch> to <remote>
  open its pull request: gh pr create --base main --head <branch>
  <id> is not completed: run fgraph land <id> again once main holds its pull request merged
  ```

  fgraph opens no pull request and names `gh pr create` as the command, the
  smallest reading of the open point of S-0097. Run again while `main` lacks
  the branch, it pushes again. Run once the branch brings no change to
  `main` -- the pull request merged and `main` pulled by the developer -- it
  is taken up as any landing: it completes the work item at the commit
  `main` is on, commits the record on `main`, removes the worktree and
  deletes the branch as an unmerged one, since the host may rebase or squash
  it. With no tracker named, fgraph fetches nothing; with one, a pull request
  the tracker answers merged has `main` fetched and the remote `main` merged
  into it, a fast-forward when it can be one, a `main` holding commits its remote
  lacks merged and not refused, a conflict exiting 2 naming the git command with
  `main` as it was (`catch_up`, `src/flowgraph/development/pull_git.py`), and the work
  item completed at the short sha of its merge commit, refused when `main`
  does not hold it. A `main` that tracks no branch of a remote is
  refused by git's own words with `-- <branch> is not pushed, <id> is not
  landed`. With the tracker named and `fgraph land` given its port
  (`src/flowgraph/command/land_pull.py`), the first run reads the external
  name of the work item where its Tasks are written, the file its worktree
  holds when it has one, so a work item pushed after its start is linked
  (B-0162), refused with `fgraph tracker push` named when it has
  none, opens the tracker, reads the repository from the url of the remote
  `main` tracks (`src/flowgraph/tracker/repository.py`), then pushes the branch
  and opens one pull request through `Port.open_pull_request`, linked to the
  counterpart; it says `opened its pull request: <url>` and that the work item
  waits for its merge, and exits 0 with the work item in progress. Under
  `approver = "agent"` the same run then asks the port to approve the pull
  request (`Port.approve_pull_request`) and to complete it
  (`Port.complete_pull_request`), reads it again, and, merged, goes on to
  complete the work item at its merge commit, saying `approved its pull
  request` and `completed its pull request` after the open lines.
  Run again while the pull request is open, under agent it is neither
  published nor opened again but approved and completed under the gate
  (S-0283#1); under developer it only waits.
  Once the work item is completed and its local branch removed, the landing cuts
  the branch it published from the remote `main` tracks
  (`src/flowgraph/command/land_remote.py`), with a tracker or without, under either
  approver (S-0342). It reads the commit the branch is at there (`git ls-remote`),
  and deletes it with one `git push --force-with-lease=refs/heads/<branch>:<commit>
  :refs/heads/<branch>` when that commit is the last of the source branch the
  tracker holds for the merged pull request, as after a squash or a rebase of the
  host, or when `main` holds it; so a branch pushed to after the merge, or moved
  between the read and the push, is refused by git as stale and stays with its
  new commit. The landing says `deleted <branch> from <remote>`, or `left <branch>
  on <remote>: it holds a commit main lacks` (also where the tracker gave no
  source commit after a squash), or `left <branch> on <remote>: it moved while it
  was read`; a branch gone already, as where the host deletes it at the merge, is
  silent. Only the branch `wi/<id>-...` of this very work item is ever
  deleted, never `main`, `fgraph/record` or the branch of another work item. A
  read or a deletion git refuses is a warning on the error output with the push
  that deletes the branch at that commit alone, and the exit status of the
  landing is as it was.
- The gate of the record, when `[development] gate` names one, is a step of
  every way, run on the merge held once the work item is checked to
  complete: before the commit of a `merge-commit` or a `squash`, and before
  a `fast-forward` drops the merge and moves `main`. A gate that fails drops
  the merge held, and no later step is taken.
- With no gate set, a landing is refused before anything is merged when the
  branch of the work item
  lacks what main changed since outside the record -- `S-0002 cannot land: its
  branch lacks what main changed since outside the record: run fgraph sync in
  <worktree> first` (S-0169); a main moved by writes of the record alone
  refuses nothing, nor does a `fast-forward`, which has its own refusal. When main
  holds the branch already, it is never refused for what main changed outside the
  record (B-0163): the host merged it. With a
  gate set the landing goes on and the gate checks the merge held; the read is
  `behind_main` of `src/flowgraph/development/sync_git.py`. `behind_main` counts a
  file only when main changed it since the branch and its content still differs
  from the branch's, so the squash commit of the branch's own work counts as
  nothing and a landing taken up after it completes with no sync (B-0067).
- With `[delivery] push = true` `main` is pushed right after the merge,
  before anything of the record is written, and again as the last step of
  every way, with the tag between them (below), once the landing is
  whole: after the commit of the record that
  completes the work item, the removal of the worktree and the branch landed,
  and the branch of the next work item of a Feature. `main` is pushed to the
  branch it tracks on its remote, and the landing says `pushed main to
  <remote>` once, on a line of its own. A step refused before a push takes
  no push. The branch `main` tracks is read before the merge, through the step
  `upstream` of the landing, so a `main` that tracks none merges nothing.
  Under `[delivery] main = "pull-request"` `main` is pushed at neither step:
  the landing ends, after the install, with its record carried by one
  record-pull-request (below).
- A first push git refuses -- a remote it cannot reach -- leaves the work item
  started and merged, its
  branch and its worktree as they were, no next work item started and no tag
  made; nothing is undone, since history only moves forward. The landing
  exits 2 naming the git command and its error, then `-- main is not pushed
  -- <id> is merged at <sha> and not completed -- run fgraph land <id>
  again`. The last push refused, once the work item is completed, leaves the
  landing as it is, the reading of the agent for S-0090: `main` merged, the
  work item completed and committed, the worktree and the branch removed, the
  next work item started with its branch. It keeps the lines of the landing on
  the output and exits 2 naming the git command
  and its error, then `-- <id> is landed at <sha>, main is not pushed -- run git push
  <remote> refs/heads/main:<ref>`, the remote and ref `main` tracks; the push is
  left to the developer. A last push the policy of the remote refuses (TF402455)
  exits 2 with `-- <id> is landed at <sha>,
  main is not pushed` on its line, then a line of its own: the remote takes
  changes of `main` by pull request alone, the key `delivery.main` set to
  `pull-request` with `fgraph config set`, then `fgraph record push`; no git
  command is named there.
- A landing is taken up when the branch of the work item brings no change to
  `main`, merged by hand or by a landing that stopped after its merge, by
  each way of merging: merge-commit, squash, fast-forward or pull-request.
  It makes no merge and no commit, checks that the work item completes, runs
  the gate again on the tree `main` has, and completes the work item at the
  commit `main` is on, then pushes and removes as a landing does. A
  fast-forward taken up after `main` moved on is refused as a fast-forward
  is, `main` holding a commit the branch lacks. A `pull-request` landing is
  taken up as any landing, once `main` holds its pull request merged.
- With `[delivery] tag = "feature-close"` the landing that will complete a
  Feature -- the one of its last work item -- tags `main`, and with
  `tag = "close"` so does the landing of a work item that stands alone
  (S-0123). The tag is on the commit of the landing, made after the first
  push of `main` and before the write that completes the work item
  (`release_landing`, `src/flowgraph/development/release_tag.py`), so the record
  at the tag lists the work item InProgress, the cost of completing after the
  tag. The version counts the kind of the work item landed, which the record
  does not list completed yet, with the kinds completed since the last `v*`
  tag: the next minor for a Story or a Bug, else the next patch. A landing
  taken up whose commit the last `v*` tag is on makes no second tag and
  pushes that one. The landing says `tagged <version> at <sha>` and, under
  `[delivery] push = true`, `pushed <version> to <remote>`. A work item under
  a Feature that is not its last tags nothing. A tag made by a landing bumps
  no version in a file of the project, `pyproject.toml` among them, whatever
  `delivery.bump` holds. A tag git
  refuses, or its push, leaves the work item started and merged, as a first
  push does, and exits 2 naming the git command, then `-- main is not tagged
  <version>` or `-- <version> is tagged at <sha>, it is not pushed -- run git push <remote>
  refs/tags/<version>:refs/tags/<version>`, then `--
  <id> is merged at <sha> and not completed -- run fgraph land <id> again`; a
  push of `main` git refuses makes no tag. With the development off a Feature
  closed by `fgraph complete` of its last work item is not tagged, inside a
  git work tree or outside one: the tag is a step of a landing, and `fgraph
  release` is the developer's.
  Under `[delivery] main = "pull-request"` with the push on the tag waits for the
  carry of the record (`tagged_after_carry`, `src/flowgraph/command/land_checks.py`):
  it is made on the head of `main`, after the line of the carry, and pushed,
  so the tag names a commit the remote `main` holds (S-0336#2). With the
  record-pull-request left open or the carry refused nothing is tagged and one
  line, `<version> is not tagged: main holds commits its remote lacks -- run
  fgraph release --version <version>`, names the command that makes the tag.
  The work item is completed by then, so a tag or its push that git refuses is
  answered, never raised, and never says the work item is not completed: a push
  keeps the `tagged` line and ends the error output with the `git push` that
  brings the tag (B-0221#2), a tag refused names `fgraph release --version`, with
  `--approved` where `delivery.approver` is the developer; the status is 2.
- A squash is not made by `git merge --squash`: that takes a change staged
  in the checkout into the commit and drops it with the squash. The merge of
  its own refuses such a checkout, and committed with one parent it holds
  the same work.
- A landing is refused, with nothing merged, when the development is off, on
  the trunk (`development.mode = trunk makes no branch to land`), when the
  approver is the developer and `--approved` is not given (before any git step),
  when `--message` is missing for a commit or given to a `fast-forward` or a
  `pull-request`,
  when the record is outside a git work tree, when the work tree it runs in
  is not on `main`, when `[delivery] push` is `true` and `main` tracks no
  branch of a remote (B-0023), with the line `<id> cannot land: main tracks no
  branch of a remote to push to -- run git push --set-upstream <remote> main,
  or fgraph config set delivery.push false`, checked before the branch of the
  work item is looked for (`check_main_tracked`,
  `src/flowgraph/development/delivery.py`), when no branch `wi/<id>-*` or more
  than one is there,
  when the checkout of `main` holds a change not committed (B-0050), with the line `<id> cannot
  land: the checkout of main holds changes not committed: <files> -- nothing is merged;
  commit each or take it back`, checked once the branch to land is found and before the merge
  (`check_checkout_clean`, `src/flowgraph/development/land_clean.py`), the files read by
  `dirty_checkout` of `src/flowgraph/development/checkout_dirty.py` as the commit of a Task reads
  them,
  when a `fast-forward` finds a commit on `main` that the branch lacks, when
  git refuses the merge, and -- the merge held dropped again -- when a Task
  of the work item is not completed, when the gate of the record exits with
  another status than 0, or git refuses the commit or the fast-forward. A
  step git refuses after `main` moved exits 2 saying how far the landing
  came.
- `fgraph release` tags the trunk, the reading of the agent for S-0091 of
  the release rule the developer works by. With no flag it prints the plan,
  `next v0.2.0 (minor: S-0002 is a Story); tag with --yes, --patch, --minor
  or --version`, and tags nothing; under `delivery.approver = developer` (S-0339) the plan ends
  `, each with --approved`, and a release that tags without the flag `--approved` exits 2 with one
  line that names the key and the flag, before anything is made, changed, run or asked (the check
  `check_release_approved` of `src/flowgraph/development/approval.py`; a landing keeps its own).
  Run in the checkout of `main` with `--yes`,
  `--patch` or `--minor`, it makes an annotated tag on the head of `main`, under the message `release
  <version>`, and says `tagged <version> at <sha>`. A version is
  `v<major>.<minor>.<patch>`, each a whole number with no leading zero, built
  by its smart constructor `make_version`
  (`src/flowgraph/development/version.py`); the last tag is the highest
  version among the `v*` tags, a tag that writes none passed over.
- The version is computed, a pure function of the last tag and the kinds of
  the work items completed since it: the next minor, the patch back to 0,
  when a Story or a Bug is among them -- a new behavior or a fixed one --
  else the next patch for an Upkeep or a Spike alone; `v0.1.0` when no tag
  writes a version, every completed work item counted then. `--version`
  names the version in place of the computed one, a major among them;
  `--patch` or `--minor` take the next of that bump instead of the computed
  one, and `--yes` takes the computed one (B-0160).
- A work item is completed since the last tag unless that tag holds it. A
  work item that names a commit -- the merge of its landing, or the commit
  given to `fgraph complete` -- is held when the commit of the tag is that
  commit or comes after it (`git merge-base --is-ancestor`), so one landed
  just before the tag is held whatever the clocks say. One that names no
  commit, as one completed with the development off, or a commit git does
  not know, is held when its completed time is at or before the time the tag
  was made. A Feature is no work item and counts for nothing.
- A tag is never moved or deleted. A release is refused, exiting 2 with no
  tag made, when the record is outside a git work tree, when the work tree it
  runs in is not on `main`, named as a start names it, when `--version` is
  no version or names a tag that exists, when nothing is completed since
  the last tag, or nothing at all without one, a version below the last tag, and while a work item completed
  since the last tag holds no answer of `fgraph verify`: the line is
  `S-0001, U-0001 not verified since v0.1.0: no release -- run fgraph verify
  on each first`, without `since <tag>` when there is no tag, and every such
  work item is named on it, Story then Upkeep then Bug, each by number. The
  kinds asked are those `fgraph verify` takes, a Story, a Bug and an Upkeep,
  so a Spike is not asked; a yes and a no both count as an answer. It is read
  from the row of each work item completed since the last tag
  (`WorkItemRow.verified`), every completed one when there is no tag, and a
  `--version` asked for does not pass it. One Story is left out of it: a Story
  whose When opens with the command that tags, `fgraph release` alone, with or
  without `runs`, or with `--yes`, `--patch`, `--minor` or `--version X`,
  whatever words follow (`RELEASE_WHEN` of `release_since.py`), since a release
  cannot wait for the answer of the Story it is the criterion of. A When that
  opens otherwise, a Bug and an Upkeep are asked as before; the flag and the
  version of the When are not compared with those of the release. The release
  writes no answer: after the tag it prints for each such Story
  `S-0001 is verified on the run of v0.1.0: keep the answer with fgraph verify S-0001 --yes TEXT or --no TEXT`,
  never with the plan, and the answer, yes or no, is kept with `fgraph verify`. The line of a Story an
  earlier release let through, with no answer, is another line, said with the plan too: `S-0001 Tag the
  release was let through by an earlier release with no answer: keep the answer with fgraph verify ...`,
  and it holds no release. It is an `UnverifiedError`, a
  `ReleaseError`, and `release_landing` is not asked: the tag of a landing
  asks for no answer (S-0149). A release of commits alone is tagged by
  `--patch` and `--version` on a commit on main since the tag, the plain call, `--yes`
  and `--minor` keeping the refusal. Git refuses an existing tag too, so no step of
  `fgraph` moves one. A version below the last tag is refused, exit 2, naming the version and the last tag.
- With `[delivery] push = true` the tag is pushed to the remote `main`
  tracks, once it is made, and the release says `pushed <version> to
  <remote>`. A push git refuses leaves the tag made and exits 2 naming the
  git command, then `-- <version> is tagged at <sha>, it is not pushed -- run git
  push <remote> refs/tags/<version>:refs/tags/<version>`; the lines said
  before stay on the output, the install of `[delivery] install` runs as after
  a push taken, and the note of it is committed on main and not pushed (the
  line that says so names the push of main once the tag is pushed), the
  refusal being the last line of the error output. The
  tags are read, made and pushed by steps of the git adapter
  (`src/flowgraph/development/tag_git.py`), bound by `open_git`.
- A version a project keeps in a file of its own, as `pyproject.toml`, is not
  bumped by `fgraph release` unless `[delivery] bump` is set. It is one command
  line that holds `{version}`, with no default (`BumpedBy` or `NotBumped`,
  `src/flowgraph/record/layers.py`), run through the shell, the developer's to
  set as `development.gate` is. The release runs it at the top of the work tree
  of `main` once the version is computed and before the tag, `{version}` put in
  place as X.Y.Z without the `v` (`src/flowgraph/development/bump.py`), commits
  the files it changed alone under `chore(release): bump the version to X.Y.Z`,
  says `bumped to X.Y.Z at <sha>`, and tags that commit; under `push = true`
  `main` is pushed before the tag when the bump made a commit, or, after a fetch
  of the remote `main`, when it holds commits that remote lacks; a refusal makes
  no tag and names the command to run, then `fgraph release --version <tag>`. The tree is
  read clean before the command: a dirty one, or a command that exits with
  another status than 0, is refused with exit 2, no tag made, and a failed
  command leaves its files in place, since `fgraph` reverts nothing. A command
  that changes no file commits nothing and says `delivery.bump changed no
  file`. The tag of a landing is not bumped.
- `[delivery] install` is one command line, with no default (`InstalledBy` or
  `NotInstalled`, `src/flowgraph/record/layers.py`), run through the shell, the
  developer's to set as `delivery.bump` is: the delivery ends by running it, at
  the top of the work tree of `main`, last (`src/flowgraph/development/install.py`,
  `install_said`). A landing runs it once its work item is completed and its
  worktree removed, before the last push of `main`
  (`src/flowgraph/command/land_install.py`); a release runs it once its tag is
  made and pushed. A pass says `installed: COMMAND passed` as the last line; a
  landing that passes keeps `installed: COMMAND` as a progress line of the
  landed work item, committed as `fgraph: note the install of ID`, so that push
  carries it; a release that passes keeps the install once for its tag in
  `.fgraph/releases/TAG.toml` (`src/flowgraph/development/release_install.py`),
  committed as `fgraph: note the install of TAG` and pushed under `delivery.push`,
  and writes no line on the work items it holds. A
  command that exits with another status than 0 is said on the error output as
  `fgraph: error: delivery.install = "COMMAND" exited with status N -- the
  landing stands` (`the tag stands` for a release) and the command exits 2; it
  undoes neither the landing nor the tag. A landing through a pull request that
  only publishes its branch runs no install. With the key unset both end as
  they did.
- `[delivery] install_at` is one word of the enum `InstallAt`
  (`src/flowgraph/record/layers.py`): `landing-and-release`, the default, runs the
  install as above, `release` runs it at a release alone. Under `release` a landing
  (`installed_at_end`) runs no install, prints no `installed:` line and keeps no
  progress line, and Done reads the install of a work item from the first `v*` tag
  that holds its commit alone (`src/flowgraph/across/done_item.py`): `installed no`
  until that release, `yes` after, a progress line noted earlier not read. Any other
  value is refused with exit 2, naming the two words.
- `[delivery] main` is one word of the enum `MainTakes`
  (`src/flowgraph/record/layers.py`): `push`, the default, or `pull-request`, a main
  that takes pull requests alone (F-0057#2). Under it `fgraph record push`
  (`src/flowgraph/command/record_push.py`, the shell) carries the commits of main its
  remote lacks by one record-pull-request: the parts are in
  `src/flowgraph/command/record_pull_request.py` -- `tracked_record` opens the tracker
  with a pull request linked to no work item, `carry` answers `Carried`,
  `NothingToCarry` or `LeftOpen` and `carried_lines` says each. The git steps are
  `ahead` and `push_to` of `LandingSteps` (`src/flowgraph/development/record_git.py`):
  the commits main holds beyond its remote, newest first, each with the files it
  changes on its own (a merge from every parent, so the merge of a catch-up lists
  none; `written` counts the commits that list a file, so a commit that changes none
  is carried and not counted, while `judged` still reads every one), and main pushed
  to the branch `fgraph/record` of the remote, no local branch
  made. The completion asks `MergeKind.MERGE_COMMIT` of the tracker port
  (`noFastForward` in Azure DevOps), since a squash or a rebase would leave main
  holding commits its remote lacks; a landing asks `REPOSITORY_DEFAULT`, as S-0283
  decided. `judged` refuses, after the fetch and before the catch-up, each commit
  ahead that changes a file outside the record folder, the record's own path from the
  top, raising `OutsideRecordError` (exit 2) with one line per commit; it takes an
  allowance of shas that pass whatever they change, empty here, for the bump commit
  of a release (S-0336). The wait for the merge is `settled` of
  `src/flowgraph/command/land_settle.py`, which takes the bound, the interval and the
  reads: a landing passes 10, 1 and 10 (B-0172), a record-pull-request 300, 10 and
  30 (`WAIT_BOUND`, `WAIT_INTERVAL`, `WAIT_READS`), with an ask, answering whether to
  go on, run before each read again that asks a completion a policy refused once more.
  A landing under approver agent whose completion a policy refuses reads what the
  policy waits for (`Policy`, from `src/flowgraph/tracker/azure_policy.py`): a
  required build queued, running or not listed yet is waited for with the same 300,
  10 and 30 (`held_build`) and the landing completes in the same run (B-0227#1); a
  build failed, a review and any other policy are said at once with no wait. Past
  the bound `carry`
  answers `LeftOpen`; the next run finds that pull request active, reads it again
  after the push for its new last source commit, and opens no second one. Under
  `development.approver = developer` (`Tracked.approves` false) `carry` approves,
  completes and waits for nothing: after the push and the open, or the take-up, it
  answers `LeftOpen` whose `said` is `FOR_THE_DEVELOPER`, the line that asks for a
  merge commit, since a squash or a rebase leaves main holding the commits; a host that
  deletes `fgraph/record` at the merge needs no care, the next run pushes it again and
  opens a new pull request. An abandoned one is refused by its url before the push. A landing under it is checked
  before anything is merged by `carrier` and `check_judged` of
  `src/flowgraph/command/land_record.py`: another `development.merge` than
  `pull-request` is refused, since a merge made on main puts a commit outside the
  record there, a record with no tracker too, naming `tracker.name`, and under
  `delivery.push` a commit main holds beyond its remote that `judged` refuses, each
  `LandError` (exit 2) with nothing merged or pushed. Such a landing pushes main
  neither at the merge nor at its end; under `delivery.push` it ends, after the
  install, with `carried_at_end`, which calls `carry` once and appends the line of
  `carried_lines`: one record-pull-request holds the completion, the start of the
  next work item and the progress line of the install. With `delivery.push = false`
  nothing is carried, and the record waits for `fgraph record push`. Under
  `development.approver = developer` `carried_at_end` calls `carry` as under the
  agent, which reads `Tracked.approves` itself and leaves the record-pull-request open
  with the two lines of `FOR_THE_DEVELOPER` and `carried_lines`; nothing is approved,
  completed or waited for. A carry refused
  after the completion -- `GitError`, `TrackerError`, `OutsideRecordError`,
  `ConfigError` or `TokenMissingError` -- is caught around the one call of `carry`:
  the lines of the landing are kept, the error output says `<id> is landed at <sha>,
  its record is not carried -- run fgraph record push` and the status is 2
  (`NOT_CARRIED`), as a failed install ends. A `LeftOpen` past the bound is said by
  `carried_lines`, exit 0, the work item completed. A release that tags under it is
  made by `released_by_pull_request` of `src/flowgraph/command/release_record.py`,
  which `tags_by` hands to `release_trunk` as its `tag_release` (development imports
  no module of command): the bump, then one `carry` with the whole sha of the bump
  commit (`Committed.commit`) allowed, then the tag on the head of main, the merge
  commit of the record-pull-request, and its push; main is pushed at no step.
  Before the bump, after the plan, `_check_asked` refuses a record with no tracker
  and a bump with `delivery.push = false`, and `_allowed` takes the commits ahead
  that `bumped_before` (`src/flowgraph/development/bump.py`) finds to be the bump of
  that version by an earlier run, through `differs_from` of `ReleaseSteps` in a
  worktree of their parent, and refuses by `judged` every other commit outside the
  record, each a `ReleaseError` (exit 2). Under `development.approver = developer`
  it bumps and calls `carry` as under the agent, which reads `Tracked.approves`
  itself and answers `LeftOpen` at once with the line of `FOR_THE_DEVELOPER`, so
  nothing is approved, completed or waited for. A `LeftOpen` leaves the version bumped and untagged and names `fgraph release
  --version vX.Y.Z`, exit 0; run again, the bump of the earlier run is allowed, the
  bump changes no file, and `carry` takes up the same pull request. A carry refused
  after the bump -- `GitError`, `TrackerError`, `OutsideRecordError`, `ConfigError`
  or `TokenMissingError`, caught around its one call -- and a push of the tag refused
  keep the lines said before, with the status 2 (`NOT_CARRIED`). The note of a
  passing install of the release is committed on main by `installed_at_release`
  (`src/flowgraph/development/release_install.py`) and not pushed: it ends with
  `WAITS`, the note waiting on main for the next record-pull-request.
- `fgraph show` of a completed work item ends its text with `Done` and its JSON
  holds `done` (`null` before the completion): the six steps
  merged, tests, record, tagged, pushed, installed, each `yes`, `no` or `off` with its
  detail, read from the record, git and the configuration by `src/flowgraph/across/done_item.py` and
  worded by `src/flowgraph/status/done.py`. Merged is the commit held by `main`;
  tests is `off` with no gate, `yes` in the mode branch, `no` in the trunk; record
  counts the Tasks and names the answer of `fgraph verify`; tagged names the first
  `v*` tag that holds the commit; pushed is `off` under `delivery.push = false`, else
  whether the ref `main` tracks holds the commit; installed is `off` with the
  install unset, else whether the progress line `installed: COMMAND` is there (read
  under `delivery.install_at` `landing-and-release` alone) or the
  first `v*` tag that holds the commit has `.fgraph/releases/TAG.toml`. The
  show writes nothing, a Feature and a Task list none, and `fgraph brief` is
  unchanged. What the answers do not prove: tests is the gate of the configuration as
  it is now, and pushed the answer of the last fetch or push.
- `fgraph` makes the commits of the record; the commits of the development
  and their messages stay the developer's, the merge commit and the squash
  commit of a landing among them: `fgraph` makes it, the developer words it.
  Whether the work tree is on `main` is checked by a landing, by the start
  of a work item and by a release.

## Left out

- Class of service (expedite, fixed date, standard): left out for now. It
  comes back when the order of pulling work must differ by urgency.

## From board 1

| Board 1 | Here |
|---|---|
| Epic | `Feature` |
| issue ending in a behavior | `Story` |
| issue ending in a step | `Upkeep` |
| bug | `Bug` |
| spike | `Spike` |
| Task | `Task` |
| todo | the bare type, in Backlog |
| doing | `StartedX` |
| blocked, a state | `BlockedX`, a type shown in InProgress |
| done | `CompletedX` |
| pruned | `RemovedX` |

### Archive

The developer decided on 2026-11-23, on S-0120, after Q-0001 answered no: a
repository that adopts fgraph keeps its `.board/` whole as an archive. It
starts a record beside it with `fgraph init`, points at it with `fgraph config
set archive.board .board`, and files the open work by hand with `fgraph add`.
fgraph converts no item, and the closed ones stay where they are.

The pointer is `[archive] board` of `config.toml`, a path as written, taken
from the directory that holds the record. It has no default and `fgraph init`
writes none. With it set, `fgraph show` of the letter E, W or T in either
case, a dash and a number of 1 or more exits 2 with one line, the id as board
1 writes it, at least three digits. For W-123 in a project under
`/src/project`:

```text
fgraph: error: W-123 is in the archive of board 1 at /src/project/.board -- read its file: /src/project/.board/items/W-123.md
```

fgraph reads the shape of the text alone: it opens no file of the archive,
does not ask whether the path is there, and writes there never -- its commits
name the files of the record alone. A T id is read as `T-0456` by the rule of
Ids and named back as `T-456`. `fgraph show` of a T id the record holds prints
the Task -- its work item, title, expected output, check and state -- so the
archive is named only for a T id the record does not hold (B-0061). `w123` and
`e7`, with no dash, stay names of terms. With no pointer every such text is refused as before, and `show` alone
answers: every other command refuses an old id as it did.

### Records measured

The seven board 1 records, read on 2026-11-23 by the board script alone:
`board.py --root <repo> status` for the Epics, the Tasks and the landing
line, and `board.py --root <repo> show W-nnn --detail brief` on every work
item for its kind, its state and its parent. A cell is the count by state,
todo/doing/blocked/done/pruned, then the total in brackets.

| Repository | Epics | Tasks |
|---|---|---|
| `~/.claude` | 0/0/0/48/0 (48) | 2/0/0/1294/68 (1364) |
| `advent-of-code-2025` | 0/0/0/0/0 (0) | 0/0/0/0/0 (0) |
| `chaos-to-simple` | 0/0/0/20/0 (20) | 0/0/0/512/8 (520) |
| `gflow` | 0/0/0/1/0 (1) | 0/0/0/12/0 (12) |
| `stats` | 0/0/0/3/0 (3) | 2/0/0/85/1 (88) |
| `surrogate-models` | 1/1/0/16/2 (20) | 30/0/1/410/77 (518) |
| `svrf-parser` | 0/0/0/16/0 (16) | 0/0/0/381/32 (413) |
| all seven | 1/1/0/104/2 (108) | 34/0/1/2694/186 (2915) |

The work items by kind:

| Repository | issue | spike | bug |
|---|---|---|---|
| `~/.claude` | 0/0/0/365/13 (378) | 0/0/0/22/2 (24) | 2/0/0/255/8 (265) |
| `advent-of-code-2025` | 0/0/0/0/0 (0) | 0/0/0/0/0 (0) | 0/0/0/0/0 (0) |
| `chaos-to-simple` | 0/0/0/156/0 (156) | 0/0/0/4/0 (4) | 0/0/0/75/1 (76) |
| `gflow` | 0/0/0/3/0 (3) | 0/0/0/0/0 (0) | 0/0/0/0/0 (0) |
| `stats` | 1/0/0/25/0 (26) | 0/0/0/0/0 (0) | 1/0/0/11/1 (13) |
| `surrogate-models` | 13/1/0/118/17 (149) | 2/0/0/6/5 (13) | 6/0/0/36/1 (43) |
| `svrf-parser` | 0/0/0/108/2 (110) | 0/0/0/10/10 (20) | 0/0/0/54/1 (55) |
| all seven | 14/1/0/775/32 (822) | 2/0/0/42/17 (61) | 9/0/0/431/12 (452) |

The work items by parent: a standalone root, under an Epic, or nested under
another work item. A work item whose brief prints an item it `continues` is
counted apart; `continues` is printed on the successor of a pruned item, the
other side of `pruned.successor`, stored by neither (Field map).

| Repository | Work items | Standalone | Under an Epic | Nested | Continues |
|---|---|---|---|---|---|
| `~/.claude` | 667 | 403 | 264 | 0 | 11 |
| `advent-of-code-2025` | 0 | 0 | 0 | 0 | 0 |
| `chaos-to-simple` | 236 | 43 | 193 | 0 | 1 |
| `gflow` | 3 | 0 | 3 | 0 | 0 |
| `stats` | 39 | 12 | 27 | 0 | 0 |
| `surrogate-models` | 205 | 50 | 155 | 0 | 5 |
| `svrf-parser` | 185 | 66 | 119 | 0 | 6 |
| all seven | 1335 | 574 | 761 | 0 | 23 |

Every sum by kind and by state equals the total `status` prints for its
record, and the Tasks the briefs list, each counted once, equal the Task row
of `status`. No work item of the seven has another work item as parent.

The `landing:` line of each record, as `status` prints it:

- `~/.claude`: `ff-main, approver agent, branch ids local, tag root-close,
  ci none, worktree ../.claude.worktrees, branch max 1d, gate make -C
  skills/board/scripts check, lanes 3`
- `advent-of-code-2025`: `ff-main, approver developer, branch ids local, tag
  epic-close, ci none, worktree ../advent-of-code-2025.worktrees, branch max
  1d, lanes 1`
- `chaos-to-simple`: `main, approver agent, branch ids local, tag
  epic-close, ci none, on main, no branches, gate make check, lanes 1`
- `gflow`: `pr, approver developer, branch ids local, tag epic-close, ci
  pipeline, worktree ../gflow.worktrees, branch max 1d, lanes 1`
- `stats`: `ff-main, approver developer, branch ids local, tag none, ci none,
  worktree ../stats.worktrees, branch max 1d, lanes 1`
- `surrogate-models`: `ff-main, approver agent, branch ids local, tag
  epic-close, ci none, worktree ../surrogate-models-wt, branch max 1d, lanes
  1`
- `svrf-parser`: `pr, approver agent, branch ids remote, tag epic-close, ci
  pipeline, worktree ../svrf-parser.worktrees, branch max 1d, lanes 3`

### Field map

The fields of a board 1 item, read on 2026-11-23 by the board script alone:
`show <id> --detail full` on, in `surrogate-models`, the Epics E-007
(pruned), E-018 (done), E-019 (doing) and E-020 (todo), the issues W-045
(pruned), W-187 (done) and W-197 (doing), the spikes W-044 (pruned), W-061
(todo) and W-195 (done), the bugs W-181 (todo), W-185 and W-188 (done), the
Tasks T-118 (todo), T-476 (done), T-492 (pruned) and T-493 (blocked); in
`~/.claude` W-141, W-143, W-145, W-153, W-664 and T-311; in `svrf-parser`
W-008; beside `sections`, `status`, `tree E-019`, `knowledge --search` and
`config show`. `--detail full` prints no `reasoning`, `created`,
`filed_during`, `amends`, `remote` or `pre_empted_by`, so `--detail raw` was
read too: on E-002, W-185, W-187, T-492 and T-493 of `surrogate-models`, on
W-143, W-153, W-157, W-159, W-161 and W-664 of `~/.claude`, and on W-008 and
W-125 of `svrf-parser`. Raw prints the file of the checkout: for T-492 and
T-493, worked on the branch of W-197, it still reads `doing` and `todo`
where `full` reads pruned and blocked. No bug is doing and no work item is
blocked in any record today; W-008 of `svrf-parser` was blocked once, by its
History. An id alone below is of `surrogate-models`, `(c)` marks
`~/.claude` and `(s)` `svrf-parser`. The fgraph side is this file, the help
of `fgraph` and the state types of `src/flowgraph` on this branch. A field
fgraph could hold only as free text in a description is `lost`: a
description carries no meaning the planning skill reads. An item of the
Backlog that aims at a gap is named in its row; the field is lost today.

Every item:

| Field | Seen on | In fgraph | Verdict |
|---|---|---|---|
| id `E-nnn`, `W-nnn`, `T-nnn` | every item | a new id by kind, `F-`, `S-`, `U-`, `B-`, `Q-`, `T-` and four digits (Ids); the old id stays in the archive, named by `fgraph show` (S-0120, Archive) | converted: a new id; the old one lost |
| title | every item | the title | kept |
| `created`, a day | raw W-187, T-492 | `created`, a time | converted: the day becomes a time |
| the external token, `W-008 (AB#3128)`, and `remote:` -- `token`, `synced`, `pushed`, `text`, `parent` | raw W-008 (s), W-125 (s) | none; no item of the Backlog names it | lost |

An Epic:

| Field | Seen on | In fgraph | Verdict |
|---|---|---|---|
| `parent: root` | E-019 | a Feature is the top level (Levels) | kept |
| `## Hypothesis` | E-019 | none: a Feature holds a title, a description and its criteria (Attributes) | lost |
| `## Outcome` | E-019 | none | lost |
| a criterion `ACn Given ... When ... Then ...` | E-019 AC1 to AC8, E-007 AC2, AC3 | `--criterion`, free text (Acceptance criteria) | converted: its text a criterion; its label `ACn` dropped |
| the work item a criterion names, `-> W-189` | E-019 | none (F-0013, S-0100) | lost |
| a criterion nested under another, `ACn.k` | on no item read; E-035 (c) AC3 states the form | none: the criteria are a flat list | lost |
| `relations.depends_on` | E-007 on E-006 | none: `--depends-on` is refused on a Feature (Depends on) | lost |
| `relations.pre_empted_by`, set by a park | raw E-002, empty; its park in E-002#v4 | none: no park | lost |
| its ledger, `ledgers/E-nnn.md` | E-018 evidence | none | lost |

A work item, of every kind:

| Field | Seen on | In fgraph | Verdict |
|---|---|---|---|
| `kind: spike`, `kind: bug` | W-195, W-188 | `Spike`, `Bug` (From board 1) | kept |
| `kind: issue` with `issue.then: behavior` | raw W-187 | `Story` | converted: the kind from `then` |
| `kind: issue` with `issue.then: step` | raw W-664 (c) | `Upkeep` | converted: the kind from `then` |
| `kind: issue` with no `then` | raw W-153 (c) | unknown | unknown: settled by a rule for its kind, the developer's |
| `parent`, an Epic or empty | W-187, raw W-153 (c) | `parent`, a Feature or standing alone | kept |
| `reasoning` | raw W-187 `deductive`, W-125 (s) `abductive` | none | lost |
| `## Hypothesis` of an issue or a bug | W-187, W-188 | none: a Story, an Upkeep and a Bug take none | lost |
| `tasks` | W-197 | the Tasks in the file of the work item | kept |
| no `tasks` line | W-044, W-045, both pruned | a work item holds a tuple of Tasks (`src/flowgraph/work_item/model.py`) | unknown: whether the record reads one with none; the Probe settles it |
| the branch of a doing one, `wi/W-197-no-review-mark-is` | `status` | the branch `fgraph start` cuts (`--slug`) | unknown: whether fgraph takes a branch it did not cut; S-0107 settles it |

An issue, a spike and a bug, by kind:

| Field | Seen on | In fgraph | Verdict |
|---|---|---|---|
| issue `## Outcome`, one Given / When / Then sentence | W-187 | `--given`, `--when`, `--then` | converted: the sentence split at its three words |
| `issue.description` | W-187 | the description | kept |
| spike `## Hypothesis`, a yes/no question | W-195, W-061 | `--hypothesis` | kept |
| `spike.research_question`, printed `question` | W-195, raw W-125 (s) | none | lost |
| `spike.hypothesis`, printed `conjecture` | W-195, raw W-125 (s) | none | lost |
| spike `## Outcome`, the Given / When / Then of its decision | W-195 | none | lost |
| `spike.decision` | W-195 | the decision of a `CompletedSpike`, `complete --decision`; a Spike completed before the answer was taken holds `NoReply` as its answer, never no answer (States are types) | kept |
| `bug.actual` | W-188 | `--observed` | kept |
| `bug.expected` | W-188 | `--expected` | kept |
| bug `## Outcome`, a Given / When / Then | W-185, where it differs from `expected` | none | lost |
| `bug.input` | W-188 | none | lost |
| `bug.steps` | W-188 | none | lost |
| `bug.technical` | W-188 | none | lost |

A Task:

| Field | Seen on | In fgraph | Verdict |
|---|---|---|---|
| title `<Verb> <object> -> <output>` | T-476 | the title, an output title (Titles) | kept |
| `parent`, a work item | T-476 | the work item whose file holds it | kept |
| `## Action` | T-476 | `--description`, the one free text of a Task | converted: the brief becomes the description |
| `## Output` | T-476 | `--output`, the expected output | kept |
| `## Check`, the command before ` -- ` or ` -> ` | T-476, T-492 | `--check`, run by `complete` | converted: the command alone |
| `## Check`, the expected result, `prints 2` | T-492, T-476 `prints "1 passed"` | none: `complete` judges the exit status alone (Persistence, S-0089) | lost |
| `relations.depends_on` | raw T-492, T-493, empty on both | none: a Task takes none | lost |
| a Finding of a Task, `T-023: fact:` on its work item | W-008 (s) | a knowledge line of the work item (Attributes) | kept |

The payload of each state:

| Field | Seen on | In fgraph | Verdict |
|---|---|---|---|
| `todo`, no payload | T-118, E-020, W-061 | the bare type, in Backlog | kept |
| `doing`, no payload | W-197, E-019 | `started`, a time | converted: the day of the `doing` History line |
| `blocked` of a Task: `reason`, `since`, `waiting_on` | T-493 | a `BlockedTask`: `reason`, `since`, `waiting_on` (`fgraph block`) | kept; `since` a day read as a time |
| `blocked` of a work item | on none today; W-008 (s) History | a `BlockedWorkItem`: `reason`, `since`, `waiting_on` (`fgraph block`, S-0138) | kept |
| `blocked` of an Epic | on none | a `BlockedFeature` | kept |
| `done.on` | W-187, T-476, E-018 | `completed`, a time | converted: the day becomes a time |
| `done.evidence` of a work item | W-187 `merged into main at f184dc1`, W-008 (s) `PR 339; merged d4cba3e; build 1806 succeeded; ...` | `commit`, a sha of 7 to 40 hex digits (Evidence) | converted: the sha; the rest of the text lost |
| `done.evidence` of a Task | T-476 `65312dd; make test ...: [DONE] tests passed` | `commit` | converted: the sha; what the check printed lost |
| `done.evidence` of an Epic | E-018, a ledger, the ACs, a tag | the commit of its last work item (Evidence) | converted: that commit; the text lost |
| `pruned.on`, `pruned.reason` of a work item in todo | W-044, W-045 | `removed`, `reason` (`fgraph remove`) | kept |
| `pruned` of a work item from doing | W-143 (c), its History `doing` then `pruned` | a `RemovedWorkItem` reached from InProgress, `fgraph remove` on main (S-0148, Persistence) | kept |
| `pruned` of a Task | T-492, T-311 (c) | a `RemovedTask`: `removed` and `reason`, kept inside a started or completed work item (S-0147, `src/flowgraph/task/model.py`); its successor still lost (below) | kept |
| the done Tasks of a pruned work item | W-143 (c), T-314 and T-315 | a `RemovedWorkItem` holding its completed Tasks with their commits (S-0148) | kept |
| `pruned.on`, `pruned.reason` of an Epic | E-007 | a `RemovedFeature`: removed on, reason | kept |

The relations:

| Field | Seen on | In fgraph | Verdict |
|---|---|---|---|
| `depends_on`, work item to work item | W-061 on W-059, W-129, W-164 | `depends_on` (Depends on) | kept |
| `depends_on` naming a pruned work item | W-045 on W-044 | refused at the write, `it is removed` (Depends on) | unknown: whether a conversion may write it; the Probe settles it |
| `filed_during`, a work item | raw W-185 on W-173 | `filed_during` (Filed during) | kept |
| `filed_during`, a Task | raw W-187 on T-456 | none: it names a work item alone | converted: the work item of the Task, W-174 |
| `amends`, a work item | raw W-185 on W-173 | `amends`, a completed work item (Amends) | kept |
| `amends`, a criterion of an Epic, `E-011/AC3` | raw W-161 (c), W-157 (c), W-159 (c) | none | lost |
| `pruned.successor`, work item to work item | W-143 (c) to W-145, W-141 (c) to W-153 | `superseded_by` (Superseded by), from Backlog alone | kept |
| `pruned.successor` of a Task, to a Task or a work item | T-492 to T-518, T-311 (c) to W-153 | none: only a removed work item names one | lost |
| `continues`, printed on the successor | W-145 (c) on W-143, W-144; W-153 (c) on T-311, T-312, W-141 | `supersedes`, derived (Superseded by) | kept: derived from `successor`, stored by neither |

The knowledge lines:

| Field | Seen on | In fgraph | Verdict |
|---|---|---|---|
| a Finding, `<day> <text>` | E-018, W-187 | `fgraph note --finding`, its text and the time noted | converted: the day becomes a time |
| the type of a Finding, `fact`, `open`, `standing` | E-018 | `--standing` or `--open` on `fgraph note`, on a line of any kind; a `fact` is a line with no mark (Attributes) | converted: a `fact` becomes no mark |
| `supersedes: <ref>` ending a Finding or a Decision | E-018, W-187, W-195 | `--supersedes REF` on `fgraph note`, kept on the later line (S-0103) | converted: each ref rewritten as `<id>#<place>` |
| the ref of a line, `<item>#<k>`, `#d<k>`, `#v<k>` | `knowledge --search` (c), W-143#d3 in W-143 (c) | `<id>#<place>`, the place among every line of the item, no letter per kind (S-0103) | converted |
| `about: <term>` ending a line, of `[knowledge] terms` | on no item read; ledger E-044 (c); `config show knowledge` (c) | `--about TERM`, of a term the record holds (Terms) | converted: each word a term added first |
| a Decision, `<day>: <text>` | E-019, W-195 | `--decision` | converted: the day becomes a time |
| the burn Decision, `burn: ... (stop after 8 hours)` | E-019, W-664 (c) | a decision line; no command reads its stop | converted: the text alone |
| a Deviation, `<day>: <text>`, on a root | E-018, E-019, W-143 (c) | `--deviation`, on any work item or Feature | converted: the day becomes a time |
| the Deviations a checkpoint moved to the ledger | SKILL.md, checkpoint; on no item read | none | lost |

The History lines:

| Field | Seen on | In fgraph | Verdict |
|---|---|---|---|
| `todo`, `doing`, `done`, `pruned` | W-187, T-492 | `created`, `started`, `completed`, `removed` of the state | converted: the day of each a time; `pruned` of a Task lost |
| `blocked` | T-493 | `since` of the `BlockedTask` | converted: the day becomes a time |
| `unblocked: <why>` | W-008 (s) | none: `fgraph unblock` takes no why | lost |
| `progress: <text>`, `re-aim`, `halt at` | E-019 | none | lost |
| `progress: red: <line>` | T-476 | `fgraph note T-0001 --progress`, kept on its work item naming the Task (S-0143) | converted: the day becomes the time noted |
| `progress: structure: ...` | W-197, W-187 | `fgraph note --progress`, on the work item or a Task of it (S-0143) | converted: the day becomes the time noted |
| `progress: verified: ...` of an issue or a bug | W-187, W-188 | `fgraph verify --yes`, the `Verification` (Attributes) | converted: the answer yes with its text |
| `progress: verified: ...` of a spike | W-195 | none: a Spike is not verified (Attributes) | lost |
| `progress: verified: ...` of an Epic | E-018 | none: a Feature is not verified | lost |
| `progress: burn started ...`, `burn stopped ...` | E-018, E-019 | none | lost |
| `progress: tagged v0.14.0 at 1437f75` | E-018 | none in the record: the tag is in git (`fgraph release`) | lost |
| `note: re-parented ...`, `note: amended depends_on`, `note: rewrote finding ...` | W-188, W-061, E-018 | none: each write of fgraph is a commit in git (Persistence) | lost |
| a `draft:` block, an imported item | on no item read; SKILL.md, V13 | none | lost |

### Probe

A sample of real board 1 items converted on 2026-11-23 into scratch records
under the scratchpad of the session, each a directory of its own made with
`git init`, outside every repository, by the fgraph of this branch (`uv run
--project <worktree> fgraph`), the development off unless said. The old
items were read by `board.py show <id> --detail full`, and `raw` where
`full` omits a field. The sample: the one Epic of `gflow` whole, E-001 with
W-001 to W-003 and T-001 to T-012; in `surrogate-models` E-007, E-019, E-020,
W-044, W-045, W-061, W-181, W-187, W-188, W-195, W-197 with T-492, T-493 and
T-518; in `~/.claude` W-143 with T-314 and T-315, W-153, W-161, W-664; in
`svrf-parser` W-008. An item they name outside the sample (E-006, W-059,
T-456 of W-174, W-145, W-159, E-011) got a stand-in. Part 2 wrote item files
by hand, in the shape the commands wrote, one scratch record per case, read
by `status`, `show`, `about` and `knowledge`. The runs were made before a
restart of the session wiped the scratch directory; the lines quoted are
from those runs. Three were run again after it, each with the same line: the
day alone beside a time, the start on a branch already there, the old id.

Took by the commands:

| Item | As | What arrived | What did not |
|---|---|---|---|
| E-001 (`gflow`), whole | F-0001, S-0001 to S-0003, T-0001 to T-0012 | titles, criteria, Given / When / Then, descriptions, outputs, every old sha as `commit`, the verified text, knowledge text; the Feature completed at 2f7df5c, the commit of its last Story | the hypothesis, the outcome, the checks, every date; 51 commands, 50 commits, about 41 s |
| E-019, doing | a started Feature | `start` of a Feature starts its first work item; each `complete` starts the next | -- |
| E-020, todo; W-181, todo bug | a Feature and a Bug in Backlog | criteria, observed, expected | the bug's input, steps, technical |
| E-007, pruned | `remove`, its reason | the reason | `depends_on` E-006 |
| W-044, pruned spike, no Task | `remove` | the reason, `Tasks (0)` | -- |
| W-045, pruned, on pruned W-044 | `remove` | `depends on Q-0001`, kept when written before Q-0001 was removed | -- |
| W-061, todo spike | `add spike --depends-on` | the hypothesis, `depends on S-0002 (backlog)` | the question, the conjecture |
| W-187, done | `--filed-during` the work item of T-456 | `filed during S-0002`, the verification | the Task it was filed during |
| W-188, done bug | `add bug`, `verify --yes` | observed, expected, the verification | input, steps, technical |
| W-195, done spike | `complete --decision --answer yes` | the decision, the answer | the verification |
| W-197, doing | started, T-518 completed, T-493 blocked | `reason`, `waiting on` of the block | T-492 pruned |
| W-143, pruned from doing | started, T-314, T-315 completed at 1b19455, b3f5a63 | the two completed Tasks, its notes | the removal |
| W-153, W-664 | `add upkeep` | Given / When / Then; the burn Decision as text | -- |
| W-161 | `--depends-on` | the dependency | `amends` E-011/AC3 |
| W-008 | a Story | -- | the token, the block |

No command takes a date: none of `add`, `start`, `block`, `complete`,
`remove`, `note`, `verify` or `add term` has an option for one, and every
file they wrote holds the time of the run, `created = 2026-11-23
05:29:38+00:00`, `removed = ...`, `noted = ...`, `since = ...`, the `on` of
`[verified]`.

The checks and the commits:

- With the development off a Task takes no check: `fgraph: error: a Task
  takes no --check: the development is off -- set development.enabled = true
  in <record>/config.toml`, exit 2.
- A Task that holds a check runs it at `complete`, the development on or
  off: added with it on and completed after `config set development.enabled
  false`, it still printed `fgraph: error: T-0001 cannot complete: its check
  "make test K=test_settings" exited with status 2`. A Task reaches Completed
  with its old check only where the check passes today.
- Any sha is taken, never looked up: off, as on, `completed T-0013 of S-0001
  at c6e0f15` in a repository that holds no such commit, once the check
  passed.
- With the development on a work item started by `start` completes on main
  alone, `fgraph: error: B-0001 completes on main, in <record>: <worktree> is
  on wi/B-0001-bug-probe`, and main does not see the Tasks completed in the
  worktree until its branch is merged, `fgraph: error: B-0001 has Tasks to
  complete first: T-0015`. It reaches Completed by `land`, at the merge
  commit, not at the old sha.

Refused, each exit 2:

| Command | Line |
|---|---|
| `add feature --hypothesis`, `--outcome`, `--depends-on` | `fgraph: error: unrecognized arguments: --hypothesis ...` (the same for each) |
| `amend F-0002 --depends-on F-0001` | `fgraph: error: 'F-0001' is no Story, Upkeep, Bug or Spike id` |
| `add story --hypothesis` | `fgraph: error: unrecognized arguments: --hypothesis ...` |
| `add bug --input --steps --technical` | `fgraph: error: unrecognized arguments: --input ... --steps ... --technical ...` |
| `add story --token AB#3128` | `fgraph: error: unrecognized arguments: --token AB#3128` |
| `add story --filed-during T-0001` | `fgraph: error: 'T-0001' is no Story, Upkeep, Bug, Spike or Risk id` |
| `add story --amends F-0001`, `--amends F-0001/AC3` | `fgraph: error: 'F-0001/AC3' is no Story, Upkeep, Bug or Spike id` |
| `add story --amends S-0003`, in Backlog | `fgraph: error: a work item cannot amend S-0003: it is not completed` |
| `add story --depends-on Q-0001`, removed | `fgraph: error: a work item cannot depend on Q-0001: it is removed` |
| `remove T-0006` | `fgraph: error: a remove takes --reason or --superseded-by, or both` |
| `remove T-0006 --superseded-by T-0008` | `fgraph: error: T-0006 is a Task: it is removed with --reason alone` |
| `remove S-0001`, started | `fgraph: error: S-0001 is started already` |
| `block S-0004` | `fgraph: error: 'S-0004' is no Task or Feature id` |
| `start U-0001`, no Task | `fgraph: error: U-0001 has no Task to start with` |
| `verify Q-0002`, a Spike | `fgraph: error: Q-0002 is a Spike: fgraph verify takes a completed Story, Bug or Upkeep` |
| `note --type open`, `--supersedes U-0002#1` | `fgraph: error: unrecognized arguments: --type open` |
| `note --about landing`, no such term | `fgraph: error: no term 'landing' in the record: add it with fgraph add term` |
| `add term "Landing Mode"` | `fgraph: error: 'Landing Mode' is no term name: lowercase words of letters and digits joined by -` |
| `start S-0004 --slug no-review-mark-is`, the branch there | `fgraph: error: git worktree add --quiet -b wi/S-0004-no-review-mark-is ... failed: fatal: a branch named 'wi/S-0004-no-review-mark-is' already exists -- S-0004 is started at 9948147, its branch is not` |

A line of type or `supersedes` survives only as text: `note --finding
"fact: ... supersedes: W-664#1, W-664#2"` took and `show` prints it as given.

By a file written by hand. A refusal of the read is of the whole record:
`status`, `show` of any other item and `knowledge` exit 2 naming the one
file, `fgraph: error: <file> holds no Story: ...` followed by the lines of
the validator; a time with no offset is refused in the one line alone.

| Case | Read | Line or what was shown |
|---|---|---|
| old times, `2026-10-11 09:00:00+00:00`, in created, started, completed, the `on` of verified, noted; a completed Task whose check fails today | read, exit 0 | `verified yes 2026-10-12 UTC`, `finding 2026-10-11 UTC`; a later `note` keeps them |
| `created = 2026-10-11`, a day alone | as of the probe: read alone; `amend` rewrote it `2026-10-11 00:00:00`, no offset; since B-0026 it is refused at the read | as of the probe, beside a time with an offset, `status` and `knowledge` exit 1: `TypeError: can't compare offset-naive and offset-aware datetimes`; since B-0026 exit 2: `fgraph: error: <file> holds no Story: created = 2026-10-11 is a time with no offset: write it with one, as 2026-01-01 09:00:00+00:00` |
| the old id, `W-187.toml` | `status` exit 0 and lists nothing | `fgraph: error: 'W-187' is no Story, Upkeep, Bug, Spike or Feature id` |
| a completed work item with no Task | read | `Tasks (0)`, its commit |
| a removed work item with `started` and completed Tasks | refused | `removed.tasks.0.state Input should be 'backlog'`; `removed.started Extra inputs are not permitted` |
| a removed Task | refused | `Input tag 'removed' found using 'state' does not match any of the expected tags: 'backlog', 'started', 'blocked', 'completed'` |
| a blocked work item | refused | `Input tag 'blocked' found using 'state' does not match any of the expected tags: 'backlog', 'started', 'completed', 'removed'` |
| `depends_on` a removed work item | read | `~ S-0002  [] ...`, then `  depends on S-0001` below, `depends on S-0001 (removed)` |
| a Feature with `hypothesis`, `outcome`, `depends_on` | refused | `started.hypothesis Extra inputs are not permitted` (the same for each) |
| a Bug with `input`, `steps`, `technical` | refused | `backlog.input Extra inputs are not permitted` (the same for each) |
| a `token` | refused | `backlog.token Extra inputs are not permitted` |
| `filed_during = "T-0001"` | refused | `filed during names T-0001, which is not a bug or risk or spike or story or upkeep` |
| `amends = "F-0001/AC1"` | refused | `amends names F-0001/AC1, which is not in the record` |
| `amends` a work item in Backlog | read as of the probe; refused since B-0028 | `amends S-0001`, `amended by S-0002`: the write refused it and the read did not; since B-0028 exit 2: `fgraph: error: <file>: amends names S-0001, which is not completed` |
| a knowledge line with `type`, `supersedes` | refused | `backlog.knowledge.0.type Extra inputs are not permitted` |
| `about` a term not in the record | refused | `about names landing, which is not in the record` |
| a term with an old `added` | read | `terms (1) landing` |
| a completed Spike with a decision, no answer | read | `decision Cut the appendix ...` |
| a started Story by hand, branch `wi/S-0001-no-review-mark-is` made by git in a worktree at a path of its own | read | `status` reads its row from that worktree; T-0001 completed there; `landed S-0001 at cf960c9`, its old `started` kept |

The Field map, row by row, against the probe. Refuted:

- `created`, a day: no command takes it; a file carries it only as a time
  with its offset -- a bare day is refused when the record is read (B-0026).
- `doing`, `done.on`, `blocked` of a Task (`since`), a Finding, a Decision
  and a Deviation (`<day>`), the History lines: said converted, the day a
  time; by the commands every one is the time of the run. Converted by a
  file alone.
- `pruned.on`, `pruned.reason` of a work item in todo and of an Epic: said
  kept; `remove` keeps the reason and stamps the day of the run. Kept by a
  file.
- `## Check`, the command: said converted; with the development off it is
  refused, and on, a completed Task keeps it only when it passes today. By a
  file it is carried.
- `done.evidence` of a work item: said converted to the sha; with the
  development on a work item started by `start` completes by `land`, at its
  merge commit. The sha is kept with the development off or by a file.

Confirmed lost, refused by the command and by the read: the Epic's
`## Hypothesis`, `## Outcome` and `relations.depends_on`; the hypothesis of
an issue or a bug (no option); `bug.input`, `bug.steps`, `bug.technical`;
the external token; `blocked` of a work item; `pruned` of a work item from
doing, with the done Tasks it holds; `pruned` of a Task and its successor;
`amends` a criterion of an Epic; the type of a Finding and `supersedes`
(kept as text alone); `progress: verified` of a spike; the old id. Confirmed
converted: `filed_during` a Task, as the work item of the Task; `about`, as a
term added first, its name in lowercase words joined by `-`.

The four rows left unknown:

- `kind: issue` with no `then`: still open. `add story` and `add upkeep`
  take the same Given / When / Then, so fgraph decides nothing. The data
  offers the Outcome and the hypothesis alone: raw W-153 (c), created
  2026-10-08, and W-001 to W-003 of `gflow`, created 2026-10-11 and
  2026-10-12, hold no `then`; W-187, created 2026-11-15, holds one. W-153's
  Then, `it prints that Decision line with its item ref`, reads as a behavior
  not there before. The rule is the developer's.
- no `tasks` line: settled. A removed work item with none is taken by
  `remove` and read; a completed one with none cannot be reached by the
  commands (`has no Task to start with`) and is read from a file.
- `depends_on` naming a pruned work item: settled. The write refuses it
  once the other is removed, and keeps it when written before; the read
  takes it from a file and shows `(removed)`. A conversion writes the
  dependency before the removal, or writes the file.
- the branch of a doing work item: settled for a branch named by the new
  id. fgraph keeps no branch: it reads a started item from the worktree of a
  branch `wi/<id>-*`, wherever that worktree is, so a branch git made, and a
  start written by hand, were taken through to `land`. The branch of board 1
  carries the old id, `wi/W-197-no-review-mark-is`, which matches no fgraph
  id; it is taken only once renamed, which was not run. `start` did not
  adopt a branch already there, as the probe saw: it failed at `git worktree
  add`, left the item started with no branch, its rerun refused `S-0004 is
  started already`, and its Tasks then started on main. Since B-0027 the start
  is refused before it writes and adopts no branch.

### Gaps

Counted on 2026-11-23 by the board script alone: `show <id> --detail raw`
and `show <id> --detail full` on every id of the six records that hold
items, 4,358 ids and 8,716 calls run by `xargs -P 16`, each output saved
once to the scratchpad of the session and counted there by a small Python
script, a pattern per gap (a key of the frontmatter, a `## ` section, the
prefix of a line); `knowledge --search " "` on each record for the ledgers,
whose lines it prints with their path; `status` for the landing line. The
ids have gaps: `~/.claude` holds no W-077 (`no item W-077 on this board`)
and holds W-668, so its 667 work items run to W-668; the other records run
from 001 to their totals. `raw` of T-518 of `surrogate-models`, made on the
branch of W-197, fails (`.board/items/T-518.md not found`); its state, check
and evidence are from `full`. The Backlog was read by `fgraph status --all`
and `fgraph show`; B-0025 to B-0029 and S-0109, filed on main during this
Spike, by `fgraph show` in the checkout of main. The records below: c
`~/.claude`, cts `chaos-to-simple`, g `gflow`, st `stats`, sm
`surrogate-models`, sv `svrf-parser`; `advent-of-code-2025` holds no item.
A count is of items unless it says lines. Closed by names an item with the
words of its criterion that close the gap, `part` where they close a part of
it, or `not filed`.

Held by every record that holds items:

| Gap | Items that hold it | Closed by |
|---|---|---|
| the old id | 4,358, every item | S-0120, the Archive passage: `fgraph show` of the old id names the archive |
| the days of an item: `created`, `done.on`, `pruned.on`, `since`, the History and knowledge lines; no command takes one (Probe) | 4,358 hold `created` | part, S-0107: "every item under its kind and its bucket"; no word of a date |
| Epic `## Hypothesis` | 108, every Epic: c 48, cts 20, g 1, st 3, sm 20, sv 16 | not filed |
| Epic `## Outcome` | 108, every Epic | not filed |
| a criterion naming its work item, `-> W-nnn` | 611 criteria on all 108 Epics: c 213, cts 164, g 3, st 21, sm 114, sv 96 | S-0100, from the work item: "lists the second criterion of F-0001 as the one it realizes"; S-0101: "lists its criteria as met 1 of 2" |
| `reasoning` | 1,335, every work item | not filed |
| `## Hypothesis` of an issue | 822, every issue: c 378, cts 156, g 3, st 26, sm 149, sv 110 | not filed |
| the expected result of a Check, after ` -- ` or ` -> ` | 2,832 of 2,915 Tasks: c 1,281, cts 520, g 12, st 88, sm 518, sv 413 | not filed |
| `done.evidence` beyond a bare sha | 4,046, every done item: Epics 104, work items 1,248, Tasks 2,694 | not filed |
| the type of a Finding | 991 lines: fact 505, open 186, standing 300; g 10 | S-0102 keeps open and standing as the mark of a line, a `fact` is a line with no mark, and a line with no mark is live until a later line supersedes it, the decision of the developer of 2026-11-23; S-0104: open, standing and no mark are live alike until superseded, and `fgraph knowledge --live` lists them |
| `supersedes:` ending a line | 593 lines: in Findings 454, Decisions 111, Deviations 28; g 3 | S-0103: "lists the first as superseded by the later"; S-0104 leaves a superseded line out of `fgraph knowledge --live` |
| the ref of a line, `#k`, `#dk`, `#vk` | every knowledge line, 2,711: Findings 991, Decisions 1,213, Deviations 507 | S-0103: `<id>#<place>`, listed by `fgraph knowledge` |

Held by some records:

| Gap | Items that hold it | Closed by |
|---|---|---|
| a pruned Task, a state the read refuses | 186: c 68, cts 8, st 1, sm 77, sv 32 | part, S-0147: "each Task is kept as removed with its reason"; in a started or completed work item alone |
| a work item that holds a pruned Task | 123: c 51, cts 7, st 1, sm 40, sv 24; of them done 74, pruned 48, doing 1 (W-197) | part, S-0147: a removed work item holds Tasks in Backlog alone |
| a work item pruned after `doing` | 6: c 2, cts 1, sv 3, each holding a pruned Task | part, B-0025; S-0148: "it is listed under Removed with its reason, its Tasks that were not completed removed with it" |
| the done Tasks of a pruned work item | 3 work items: c 1, sv 2 | S-0148: a removed work item keeps its completed Tasks |
| a blocked work item | 0 today; 67 `blocked` History lines on work items | part, B-0025 |
| the successor of a pruned Task | 49: c 26, cts 4, sm 14, sv 5 | not filed |
| an issue with no `then` | 601: c 281, cts 156, g 3, sm 90, sv 71 | not filed: its kind is a rule of the developer (Probe) |
| spike `research_question`, `hypothesis`, `## Outcome` | 61 each, every spike: c 24, cts 4, sm 13, sv 20 | not filed |
| bug `## Hypothesis`, `## Outcome`, `input`, `steps` | 452 each, every bug: c 265, cts 76, st 13, sm 43, sv 55 | not filed |
| bug `technical` | 392: c 245, cts 46, st 12, sm 42, sv 47 | not filed |
| `depends_on` of a Task | 494: c 277, cts 5, g 9, sm 138, sv 65 | not filed |
| a knowledge section of a Task's own | 19: c 8, cts 2, g 1, sm 6, sv 2 | not filed: `fgraph note` takes a work item, so its lines move to it |
| `filed_during` a Task | 553: c 260, cts 91, st 16, sm 112, sv 74 | not filed: the work item of the Task is kept (Probe), the Task lost |
| `amends` a criterion of an Epic | 8: c 4, sm 4 | not filed |
| `depends_on` of an Epic | 5: c 1, sm 4 | not filed |
| a nested criterion `ACn.k` | 9 on E-001 and E-003 of st | not filed |
| done with no sha in its evidence | 58: Tasks 53 (c 38, sm 15), work items 5 (c 4, sm 1) | not filed |
| a Check in prose, no ` -- ` or ` -> ` | 83, all of c | not filed |
| the Deviations a checkpoint moved to a ledger | 27 sections in 13 ledgers: c 5 in 4, st 1 in 1, sm 5 in 3, sv 16 in 5 | not filed |
| the branch of the doing work item, named by its old id | 1, W-197 of sm | B-0027 refuses the start before it writes and takes over no branch; a branch git made beside a start written by hand is read through to land (Probe); the rename not filed |
| `depends_on` a pruned item | 39: c 14, sm 23, sv 2 | none needed: written before the removal, or by a file (Probe) |

Lost by a decision taken, or of no use once converted. The decisions are
quoted; `reading` marks a judgment of this Task, not a fact:

| Gap | Items that hold it | Why |
|---|---|---|
| the external token, `remote:` | 614, every item of sv | decision on F-0007: "external sync is later, with no order asked"; `docs/board-review.md`, group 8, "drop for now" |
| a `draft:` block | 0 seen | the same |
| `pre_empted_by`, a park | 2 Epics of sm; 9 park sections in ledgers | decision on F-0007: "left out as overhead -- park" |
| the stop of a burn Decision | 243 burn Decisions, 147 burn History lines | decision on F-0007: burn "stays in the planning skill and not in fgraph"; the line converts as text |
| a ledger as an archive | 106: c 48, cts 20, g 1, st 3, sm 18, sv 16 | reading: a view rebuilt from the items (`docs/board-review.md`, group 7); its checkpoint Deviations are not, above |
| `note:` and `progress: tagged` History lines | 1,133 and 348 lines | reading: git holds each write and each tag (Field map) |
| `progress: red:` | 1,366 lines | reading: the red proof gates a close in board 1; nothing reads it of a done Task, and no Task in flight holds one; since S-0143 `fgraph note --progress` keeps such a line on a work item or a Task |
| `progress: structure:`, the other progress lines, `unblocked: <why>` | 654, 339 and 174 lines | reading: a story of the work, read by no gate; since S-0143 `fgraph note --progress` keeps such a line on a work item or a Task; the lines of an Epic and `unblocked: <why>` are not filed |
| `progress: verified:` of a spike, of an Epic | 20 and 58 lines | reading: a Spike keeps its decision and answer, and S-0101 shows a Feature met k of n; not filed as such |

The configuration, the `landing:` line of Records measured against F-0012
and `fgraph config show`:

| Board 1 | Records | Closed by |
|---|---|---|
| `main`, no branches | cts | `development.mode = trunk`, S-0096: "no branch and no worktree was made" |
| `pr` | g, sv | `development.merge = pull-request`, S-0097: "its branch is pushed with a pull request opened" |
| `branch max 1d` | all but cts | `development.branch_max`, S-0098: "a line of its own below the work item says its branch is older than 1d" |
| `approver agent`, `approver developer` | all seven | `development.approver` and `--approved`, S-0099: "it exits 2 saying the landing waits for the developer" |
| `gate`, `lanes 3` | c, cts; c, sv | `development.gate`, `development.parallel`, kept |
| `tag epic-close`; `tag root-close`; `tag none` | five; c; st | `delivery.tag`, `feature-close`, `close` or `none`; `close` tags a standalone root, S-0123 |
| `ci pipeline`, `branch ids remote` | g, sv; sv | not filed; external sync is later (F-0007) |

The work in flight a conversion must carry, by the composed state of `full`:

| Record | Epics | Work items | Tasks |
|---|---|---|---|
| c | none | 2 bugs todo, W-666 and W-668 | 2 todo |
| st | none | 1 issue and 1 bug todo | 2 todo |
| sm | E-019 doing, E-020 todo | W-197 doing; 13 issues, 6 bugs, 2 spikes todo | 30 todo, T-493 blocked |
| cts, g, sv, advent-of-code-2025 | none | none | none |

Two results the migration rests on, from the Probe:

- By files, not by commands. No command takes a date, so every converted
  item would carry the time of the run; with the development off a Task
  takes no `--check`, and with it on `complete` runs the old check and
  refuses when it fails today, and a work item reaches Completed by `land`
  at its merge commit, not at the old sha. Files with the old times, the
  old checks and the old shas were read with exit 0. A file must write each
  time with its offset: a day alone is refused when the record is read, exit
  2, in one line naming the file (B-0026). Whether the 2,694 done Tasks would pass their checks
  today was not counted: it means running every old check in its
  repository.
- States the read refuses, whatever writes them: a removed Task, a blocked
  work item, a removed work item with `started` or a Task out of Backlog
  (Probe); and, from the model, a completed or started work item that holds
  a Task no state of fgraph takes (Field map, a pruned Task). Items in such
  a state: c 119 (68 Tasks, 51 work items), cts 15 (8, 7), g 0, st 2 (1,
  1), sm 117 (77, 40), sv 56 (32, 24), 309 in all; advent-of-code-2025 0.
  No work item is blocked today. Only `gflow` and `advent-of-code-2025`
  convert without a change of the model or the drop of a pruned Task.

Against the passages above: the Field map rows `done.evidence` of a work
item and of a Task, "converted: the sha", fail on the 58 done items whose
evidence holds no sha, as T-010 of c, `scratch t010: make check exit 0, ...`;
the row `## Check`, "converted: the command alone", cannot cut the 83 Checks
of c in prose, as `... returns nothing`, by a rule, the pattern being a word
of a result with no separator; the row of a nested criterion, "on no item
read", meets 9 on E-001 and E-003 of `stats`; and the row of a Finding of a
Task, kept on its work item, leaves out the 19 Tasks that hold a section of
their own. Every count by kind and state agrees with Records measured.

The answer to Q-0001: no. Every record that holds items holds fields fgraph
has no place for -- the Hypothesis and Outcome of all 108 Epics, the
`reasoning` of all 1,335 work items, the expected result of 2,832 Checks --
and five of the six hold states the read of fgraph refuses, 309 items.

The gaps split three ways; which records hold each is observed, and that a
gap must close is the reading of the hypothesis itself, no field the
planning skill reads lost, with F-0015's "every item kept with its state and
its relations". The decision of what to build is the developer's.

- Before any record converts, held by all six: the write path by files with
  times (S-0107), the old id (S-0106), the criterion link (S-0100, S-0101),
  the type of a Finding (S-0102), `supersedes` and the ref of a knowledge
  line (S-0103); not filed: the Epic Hypothesis and Outcome, `reasoning`, the
  Hypothesis of an issue, the expected result of a Check, the evidence beyond
  its sha.
- For some records: the refused states, 309 items in c, cts, st, sm and sv
  (B-0025, part); the rest of the second table, each with its records. On
  top of the first list `gflow` holds 3 issues with no `then`, 9 Tasks with
  `depends_on` and 1 Task with knowledge of its own, and no refused state.
- Lost by a decision taken: the external token and `draft:` (sync later),
  the park, the stop of a burn. Of no use once converted, a reading: the
  ledger as a view, the `note:`, `tagged`, `red:`, `structure:`, other
  progress and `unblocked:` History lines.

## Open questions

- Can a Task start before its work item is started? The reading: no.
- Can a started work item whose Tasks were all removed still be completed, or
  must it be removed?
- Can an item be blocked before it is started? The reading: no, only a
  started item.
- What can the title constructors check? A first word against a closed list
  of verbs -- directional for an outcome, imperative for an output -- and a
  named artifact can be checked; that the shift is measurable cannot.
- How does the outcome form read on a `Spike`, whose work ends in a decision
  and not in a metric? The reading: its target state is the question settled,
  as in "Settle whether one file per item can hold the record".
