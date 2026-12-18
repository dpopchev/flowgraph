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

Each section below has a diagram of the states, a table of the moves, and a table of the
attributes by state. In a table of the moves, the last column lists the states that refuse the
move; what else refuses a command is listed under the table. In a table of the attributes,
required means the state always holds it, optional that it may hold it, and absent that it
never does.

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
- `knowledge` holds the findings and decisions noted on the Feature, `about` the terms it is about,
  and `external name` the name its counterpart has in a tracker, none before it has one.
