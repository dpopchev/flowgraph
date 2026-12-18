# The life of a Feature, a work item and a Task

This page shows what happens to the three levels of the record from the day they are filed
to the day they end: where each can stand, how it moves, what it holds in each place, and the
forms a work item may take. The commands are in [docs/reference.md](reference.md); this page
links to them and does not copy their examples.

Three words are used all along, so they are said first.

- A state is where one item stands in its life: `backlog`, `started`, `blocked`, `completed` or
  `removed`. The record writes one of these five words for each Feature, work item and Task.
- A move is a step from one state to another, made by one command of fgraph. Every move has
  a word, `start`, `block`, `unblock`, `complete` or `remove`, which is the name of its command.
- An attribute is a part an item holds, such as its title, its reason when blocked or its
  commit when completed. Some are held in every state; others only in some.

A bucket is another thing. It is the word `fgraph status` groups items by, and there are four:
backlog, in-progress, completed and removed. The five states stand in the four buckets so:
`backlog` is the bucket backlog, `completed` is the bucket completed, `removed` is the bucket
removed, and both `started` and `blocked` are in the bucket in-progress. A blocked item is an
item in-progress that cannot go on. The bucket is worked out from the state and never kept.

The sections on a Feature, a work item and a Task each have a diagram of the states, a table of
the moves, and a table of the attributes by state; two sections follow them, on the forms of a
criterion, which is what an item states must be true once it is completed, and on how each
kind of work item ends. In a table of the moves, the last column
lists the states that refuse the move; what else refuses a command is listed under the table.
In a table of the attributes, required means the state always holds it, optional that it may
hold it, and absent that it never does.

## A Feature

A Feature is the top level. It groups work items toward one outcome and holds no Task. It
starts with its first work item, is completed by itself when its last work item completes, and
may be removed while it is in the backlog, started or blocked.

```mermaid
stateDiagram-v2
    [*] --> backlog
    backlog --> started: start
    started --> blocked: block
    blocked --> started: unblock
    started --> completed: complete
    blocked --> completed: complete
    backlog --> removed: remove
    started --> removed: remove
    blocked --> removed: remove
```

| From | To | Command | Refused in |
|---|---|---|---|
| backlog | started | `fgraph start ID` | started, blocked, completed, removed |
| started | blocked | `fgraph block ID` | backlog, blocked, completed, removed |
| blocked | started | `fgraph unblock ID` | backlog, started, completed, removed |
| started | completed | `fgraph complete ID` | backlog, completed, removed |
| blocked | completed | `fgraph complete ID` | backlog, completed, removed |
| backlog | removed | `fgraph remove ID` | completed, removed |
| started | removed | `fgraph remove ID` | completed, removed |
| blocked | removed | `fgraph remove ID` | completed, removed |

The commands are [fgraph start](reference.md#fgraph-start), [fgraph block](reference.md#fgraph-block),
[fgraph unblock](reference.md#fgraph-unblock), [fgraph complete](reference.md#fgraph-complete) and
[fgraph remove](reference.md#fgraph-remove). `block` takes a `--reason` and a `--waiting-on`, and
`remove` a `--reason`; both refuse a blank one.

A state refuses a move in these words, with the id of the Feature in front:

- `ID is started already`, for a start of a started Feature.
- `ID is in Backlog: start it first`, for a block or a completion of one in the backlog.
- `ID is blocked already`, for a block of a blocked one.
- `ID is blocked: unblock it first`, for a start of a blocked one.
- `ID is not blocked`, for an unblock of one in any other state.
- `ID is completed already`, for any move of a completed one.
- `ID is removed already`, for any move of a removed one.

A command refuses more than the state does:

- A start refuses a Feature with no work item in the backlog, one whose first work item has no
  Task, and one whose first work item depends on a work item not yet completed.
- A completion refuses a Feature one of whose work items is neither completed nor removed, and
  takes no `--commit`: the Feature is completed at the commit of its last completed work item.
- A removal refuses a Feature one of whose work items is started.
- A blocked Feature refuses to start any work item under it, until it is unblocked.

| Attribute | Required in | Optional in | Absent from |
|---|---|---|---|
| id, title, description, criteria, created | all | none | none |
| knowledge, about, external name | none | all | none |
| started | started, blocked, completed | none | backlog, removed |
| reason | blocked, removed | none | backlog, started, completed |
| since, waiting on | blocked | none | backlog, started, completed, removed |
| completed, commit | completed | none | backlog, started, blocked, removed |
| removed | removed | none | backlog, started, blocked, completed |

- `reason` is why the Feature is blocked or why it was removed; `since` is when it was blocked;
  `waiting on` is who or what the block waits on.
- `commit` is the commit of the last work item completed under the Feature, and holds none when
  no work item was completed.
- `knowledge` holds the findings and decisions noted on the Feature, a decision being what was
  decided on it and why, `about` the terms it is about, and `external name` the name its
  counterpart has in a tracker, none before it has one.

## A work item

A work item is the level that holds the Tasks, and it stands alone or under one Feature. It is
of one of five kinds:

- A Story is a behavior the user can run and sees what was not there before.
- An Upkeep restructures what already runs and leaves its behavior unchanged.
- A Bug is a behavior that is wrong, and its work is to fix it.
- A Spike is a question or a comparison of options, and its work ends in a decision.
- A Risk is what may go wrong and has not, and it ends in a decision too.

Its kind says how its work ends, never its size; how each kind ends is in the table of the ends
below. A work item needs a Task before it is started. A Risk with no Task is closed from the
backlog, which is to say completed with a decision and an answer, and a work item with no Task
may be removed.

```mermaid
stateDiagram-v2
    [*] --> backlog
    backlog --> started: start
    started --> blocked: block
    blocked --> started: unblock
    started --> completed: complete
    backlog --> completed: complete
    backlog --> removed: remove
    started --> removed: remove
    blocked --> removed: remove
```

A blocked work item is not completed: it is unblocked first, and the close of a Risk from the
backlog holds no commit.

| From | To | Command | Refused in |
|---|---|---|---|
| backlog | started | `fgraph start ID` | started, blocked, completed, removed |
| started | blocked | `fgraph block ID` | backlog, blocked, completed, removed |
| blocked | started | `fgraph unblock ID` | backlog, started, completed, removed |
| started | completed | `fgraph complete ID` or `fgraph land ID` | backlog, blocked, completed, removed |
| backlog | completed | `fgraph complete ID` of a Risk | blocked, completed, removed |
| backlog | removed | `fgraph remove ID` | completed, removed |
| started | removed | `fgraph remove ID` | completed, removed |
| blocked | removed | `fgraph remove ID` | completed, removed |

The commands are [fgraph start](reference.md#fgraph-start), [fgraph block](reference.md#fgraph-block),
[fgraph unblock](reference.md#fgraph-unblock), [fgraph complete](reference.md#fgraph-complete),
[fgraph land](reference.md#fgraph-land) and [fgraph remove](reference.md#fgraph-remove). A start takes the id of
the work item, or the id of a Feature, which starts its first work item; a Risk is started by its
own id alone. A block takes a reason and what it waits on, and a remove takes a reason or the id of
the work item that supersedes it.

A state refuses a move in these words, with the id of the work item in front:

- `ID is started already`, for a start of a started one.
- `ID is in Backlog: start it first`, for a block or a completion of one in the backlog.
- `ID is blocked already`, for a block of a blocked one.
- `ID is blocked: unblock it first`, for a start or a completion of a blocked one.
- `ID is not blocked`, for an unblock of one in any other state.
- `ID is completed already`, for any move of a completed one.
- `ID is removed already`, for any move of a removed one.

A command refuses more than the state does:

- A start refuses a work item with no Task, which prints `ID has no Task to start with` and exits
  2, one that depends on a work item not yet completed, one under a Feature that is blocked, and
  one that would pass the limit of started work items.
- A completion refuses a work item one of whose Tasks is neither completed nor removed, and a
  blocked one.
- A Spike is completed with its decision and an answer, yes or no or one of its options, and a
  Risk with its decision and one of resolved, mitigated, accepted or occurred; each is refused
  without them. The answer mitigated needs a Task completed, or an item the Risk depends on
  completed, and occurred needs a Bug or a Story filed during the Risk.
- A Risk with Tasks in the backlog is closed too, with resolved, accepted or occurred: its open
  Tasks are removed with the reason that it is closed.
- A removal needs a reason or a work item that supersedes it, and refuses a blank reason. The
  Tasks of a started or blocked work item that are completed stay, and its other Tasks are
  removed with it.
- While a work item is blocked, none of its Tasks starts, completes or is unblocked; it still
  takes a new Task and a note.

What a completion is depends on the development, the part of fgraph that gives each started
work item a branch and lands it, turned on by development.enabled; in trunk mode there is no
branch, and the work is committed on main itself:

- With the development off, there is no branch and no commit is kept: `fgraph complete ID`
  completes a work item, and the commit is optional. `fgraph land` is refused: the development
  is off.
- With the development on in branch mode, a start makes a branch and a worktree, which is the
  checkout of that branch in a folder beside the checkout of main. `fgraph land ID` on main
  completes the work item and merges the branch. Run from the worktree, `fgraph land` and
  `fgraph complete` are both refused: the work item completes on main.
- With the development on in trunk mode, one work item is started at a time.
  `fgraph complete ID --commit SHA` completes it, and `fgraph land` is refused: there is no
  branch to land.

[fgraph verify](reference.md#fgraph-verify) is no move of a state. It runs on a completed Story,
Bug or Upkeep, writes its answer once, yes or no, and leaves the item completed; a no files a Bug
that amends it. It is refused for a Spike and a Risk, and a second answer is refused.

| Attribute | Required in | Optional in | Absent from |
|---|---|---|---|
| id, title, criterion, description, created, tasks | all | none | none |
| parent, realizes, complexity, knowledge, relations, about, progress, external name | none | all | none |
| started | started, blocked, completed | none | backlog, removed |
| agent | none | started, blocked, completed | backlog, removed |
| reason | blocked, removed | none | backlog, started, completed |
| since, waiting on | blocked | none | backlog, started, completed, removed |
| completed, commit | completed | none | backlog, started, blocked, removed |
| verified | none | completed | backlog, started, blocked, removed |
| removed | removed | none | backlog, started, blocked, completed |
| superseded by | none | removed | backlog, started, blocked, completed |

- `reason` is why the work item is blocked or why it was removed, and it may be empty for a
  removed one that names `superseded by`; `since` is when it was blocked and `waiting on` is who
  or what the block waits on.
- `commit` is the commit that holds the work, and holds none with the development off and for a
  Risk. A Risk closed from the backlog holds no started time, as it was never started.
- `criterion` holds the decision and the answer once a Spike or a Risk is completed.
- `agent` is the agent that holds the work item while it is started; `verified` is the answer of
  `fgraph verify`, and stays empty for a Spike and a Risk.
- `parent` is the Feature above the work item, `realizes` the criterion of that Feature it
  realizes, `relations` its dependencies and the items it was filed during or amends, and
  `progress` the notes of its progress.

## A Task

A Task is the bottom level: one deliverable of one work item, with its expected output named
and, when the development is on, the check that tells it is done. No item sits below a Task,
and it has exactly one work item above it, which holds at most one started Task at a time. A Task
is added with [fgraph add task](reference.md#fgraph-add-task).

```mermaid
stateDiagram-v2
    [*] --> backlog
    backlog --> started: start
    started --> blocked: block
    blocked --> started: unblock
    started --> completed: complete
    backlog --> removed: remove
    started --> removed: remove
    blocked --> removed: remove
```

| From | To | Command | Refused in |
|---|---|---|---|
| backlog | started | `fgraph start ID` | started, blocked, completed, removed |
| started | blocked | `fgraph block ID` | backlog, blocked, completed, removed |
| blocked | started | `fgraph unblock ID` | backlog, started, completed, removed |
| started | completed | `fgraph complete ID` | backlog, blocked, completed, removed |
| backlog | removed | `fgraph remove ID` | completed, removed |
| started | removed | `fgraph remove ID` | completed, removed |
| blocked | removed | `fgraph remove ID` | completed, removed |

The commands are [fgraph start](reference.md#fgraph-start), [fgraph block](reference.md#fgraph-block),
[fgraph unblock](reference.md#fgraph-unblock), [fgraph complete](reference.md#fgraph-complete) and
[fgraph remove](reference.md#fgraph-remove). A blocked Task is not completed: it is unblocked first.
`block` takes a `--reason` and a `--waiting-on`, `remove` a `--reason`, and `complete` the
`--commit` of its work.

A state refuses a move in these words, with the id of the Task in front:

- `ID is started already`, for a start of a started Task.
- `ID is in Backlog: start it first`, for a block or a completion of one in the backlog.
- `ID is blocked already`, for a block of a blocked one.
- `ID is blocked: unblock it first`, for a start or a completion of a blocked one.
- `ID is not blocked`, for an unblock of one in any other state.
- `ID is completed already`, for any move of a completed one.
- `ID is removed already`, for any move of a removed one.

A command refuses more than the state does:

- A start or an unblock is refused while another Task of the same work item is started: the
  refusal says to complete it or block it first.
- A start is refused while its work item is in the backlog or blocked, or completed or removed.
  An unblock is refused while its work item is blocked.
- A completion is refused when the check of the Task exits with a non-zero status.
- A removal is refused when its work item is completed or removed.

A Task takes a check by the state of the development:

- With the development on, a Task is added with `--check COMMAND`, and the command is refused
  without it. `fgraph complete` runs it, and the Task is completed only when it exits with
  status 0. A Spike holds one Task, and the Task of a Spike takes no `--check`: fgraph writes
  its check, and a `--check` given to it, at the add or at `fgraph amend`, is refused, with the
  development on or off.
- The check is meant to fail first. With the development on, `fgraph complete ID --commit SHA`
  runs it at the parent of the first commit of the Task, and refuses the Task when it exits 0
  there: the check "exits 0 before its first work commit". A Task added with `--guard` is the
  exception: its check is meant to pass at once, and no failure is asked of it.
- The commit given must change a file the brief of the Task names; a commit that changes none is
  refused: it "changes none of the files its brief names".
- The commit is asked with the development on, and `fgraph complete ID` without one is refused
  while the development is on.
- With the development off, a Task takes no `--check`: the development is off, and the command
  is refused. Its completion needs no commit.

| Attribute | Required in | Optional in | Absent from |
|---|---|---|---|
| id, title, expected output, description, created | all | none | none |
| check | none | all | none |
| started | started, blocked, completed | none | backlog, removed |
| reason | blocked, removed | none | backlog, started, completed |
| since, waiting on | blocked | none | backlog, started, completed, removed |
| completed, commit | completed | none | backlog, started, blocked, removed |
| removed | removed | none | backlog, started, blocked, completed |

- `expected output` is the result of the Task, written once, and `check` is the command that
  checks it, none when the Task takes none.
- `reason` is why the Task is blocked or why it was removed; `since` is when it was blocked and
  `waiting on` is who or what the block waits on.
- `commit` is the commit that holds the work, and holds none when the Task is completed without
  one.

## The forms of a criterion

A form is the way a criterion is stated, for the kinds that take more than one. The table gives
each form with the command that files it; each command is a line of
[fgraph add](reference.md#fgraph-add) and is run as written by a test of this page, in an empty
repository after `fgraph init`.

- A Story and an Upkeep state a Given and a When, and a Then in one of three forms: as one state
  (`--then`), as invariants, two or more (`--invariant`, repeated), or as cases, two or more
  (`--case INPUT=>OUTPUT`, repeated).
- A Bug states what was observed and what was expected, and is reproduced by its steps or by the
  id of a test that fails, and says what it was seen on, a version or a commit.
- A Spike states a hypothesis, which is a question answered yes or no, or options compared on
  measures. Its description holds a line `falsified by:` and a line `budget:`.
- A Risk states a trigger, an impact and, optionally, a response.

| Kind | Form | Command |
|---|---|---|
| Story | one state | `fgraph add story "A title" --given "a reader" --when "the reader acts" --then "the reader sees it"` |
| Story | invariants | `fgraph add story "A title" --given "a reader" --when "the reader acts" --invariant "it holds" --invariant "it refuses a blank"` |
| Story | cases | `fgraph add story "A title" --given "a reader" --when "the reader acts" --case "one=>1" --case "two=>2"` |
| Upkeep | one state | `fgraph add upkeep "A title" --given "a reader" --when "the reader acts" --then "it is as before"` |
| Upkeep | invariants | `fgraph add upkeep "A title" --given "a reader" --when "the reader acts" --invariant "it holds" --invariant "it refuses a blank"` |
| Upkeep | cases | `fgraph add upkeep "A title" --given "a reader" --when "the reader acts" --case "one=>1" --case "two=>2"` |
| Bug | steps | `fgraph add bug "A title" --observed "it fails" --expected "it works" --steps "run it" --seen-on 0.58.0` |
| Bug | test | `fgraph add bug "A title" --observed "it fails" --expected "it works" --test tests/x.py::test_it --seen-on 0.58.0` |
| Spike | hypothesis | `fgraph add spike "A title" --hypothesis "is it so" --description "$(printf 'falsified by: it is not so\nbudget: 1h')"` |
| Spike | options and measures | `fgraph add spike "A title" --option a --option b --measure speed --description "$(printf 'falsified by: a is not faster\nbudget: 1h')"` |
| Risk | trigger, impact, response | `fgraph add risk "A title" --trigger "it happens" --impact "it hurts" --response "we watch it"` |

The eleven commands of the table each leave their item about no term, which `fgraph add` warns of:
it prints `fgraph: warning: ID is about no term: tag it with fgraph amend ID --about TERM` and
exits 0 all the same.

A Bug is also read from older files in a third form, a defect with no steps and no test, which
no `fgraph add` writes. `--seen-on` takes a version, as `0.58.0`, or the sha of a commit, 7 to 40
hex digits.

## How a work item ends

Every kind of work item ends in the state `completed`, and each ends in something of its own.
A Story, a Bug and an Upkeep end in work that runs; a Spike and a Risk end in a decision. A
decision that rules a file, or the way a kind of file is written, is kept as a standing line: a
line that holds until a later one replaces it.

| Kind | Ends in | Command | Kept |
|---|---|---|---|
| Story | a landed behavior | `fgraph land ID`, then `fgraph verify ID` | the commit and the answer of the verify |
| Upkeep | a behavior proven unchanged | `fgraph land ID`, then `fgraph verify ID` | the commit and the answer of the verify |
| Bug | the fixed behavior | `fgraph land ID`, then `fgraph verify ID` | the commit and the answer of the verify |
| Spike | a decision with its answer | `fgraph land ID --decision TEXT --answer WORD` | the decision, as a standing line |
| Risk | a decision with one of four answers | `fgraph complete ID --decision TEXT --answer WORD` | the decision, and no commit |

The command in the table is the one of the development on in branch mode, for a Risk that holds
no Task it is the one in every mode. Which command ends a Spike or a Risk, as each was run:

- In branch mode, a Spike or a Risk with Tasks ends on main with
  `fgraph land ID --decision TEXT --answer WORD --message TEXT`, once its Tasks are completed.
  `fgraph complete ID` is refused from its worktree ("completes on main") and on main ("is
  completed with --commit"). A Risk that is landed takes the answer mitigated alone: any other
  is refused ("lands with the answer mitigated alone"). `--message` is needed while the merge
  is a merge commit.
- In trunk mode, it ends with `fgraph complete ID --decision TEXT --answer WORD --commit SHA`,
  and without `--commit` it is refused. `fgraph land` is refused: there is no branch to land.
- With the development off, it ends with `fgraph complete ID --decision TEXT --answer WORD`, and
  `fgraph land` is refused.
- A Risk that holds no Task is closed from the backlog by `fgraph complete ID --decision TEXT
  --answer WORD`, with no commit.

With the development off or in trunk mode, `fgraph complete` takes the place of `fgraph land` for
a Story, a Bug and an Upkeep too, as the section on a work item says. The commands are
[fgraph land](reference.md#fgraph-land), [fgraph complete](reference.md#fgraph-complete) and
[fgraph verify](reference.md#fgraph-verify).

- A Spike with a hypothesis is answered yes or no. A Spike with options is answered by one of
  its options. A Spike is refused without its decision and its answer.
- `fgraph verify` is given `--yes` or `--no`, with the text that the run of the criterion
  printed. A yes is kept as the answer; a no is kept too, and files a Bug that amends the work
  item. The answer is written once, and a second one is refused.
- fgraph verify takes a completed Story, Bug or Upkeep: a Spike and a Risk are refused.

A Risk is completed with its decision and one of four answers, each of which asks for something:

- `resolved`: the cause of the Risk is gone. Nothing else is asked.
- `mitigated`: what handles the Risk is done. It asks a Task of the Risk completed, or, for a
  Risk with no Task, an item it depends on completed.
- `accepted`: the Risk is kept as it is, and the reason is in the decision. The decision is
  kept as a standing line; that of each other answer is not.
- `occurred`: the Risk happened. It asks a Bug or a Story filed during the Risk, which is not
  removed.

A Risk is completed with no `--commit`.
