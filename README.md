# flowgraph

flowgraph keeps the record of a project's work. It enforces an agile flow --
work is planned, done and landed in small steps, each one a checked move -- and
it builds the ontology of the project on the way: its terms and how they relate.

Read next:

- [docs/quickstart.md](docs/quickstart.md): from an empty directory to a work item
  landed and verified, in 19 commands that a test runs.
- [docs/agents.md](docs/agents.md): give fgraph mcp to an agent session, read the brief of a work
  item and keep a knowledge line that governs a file.
- [docs/reference.md](docs/reference.md): every command of fgraph with its examples.
- [docs/domain-model.md](docs/domain-model.md): the model of the record, its item types,
  states and rules, the specification.

## Status

Early: `fgraph init` makes the record of a directory, `fgraph` adds a Story to it, writes its Tasks, takes them from
Backlog through InProgress to Completed, shows a Story with its Tasks and
lists the record by bucket. An Upkeep moves the same way, with its own Tasks,
and is listed beside the Stories. The Backlog is a queue that `fgraph
reorder` reorders, and a work item still in it is rewritten with `fgraph
amend`. In a git repository `fgraph` commits every write of the record
itself. A record is layered by its configuration, `.fgraph/config.toml`: it
turns the commits of the record off, and once it turns the development on,
starting a work item also checks out its branch in a worktree of its own,
completing an item names the commit that holds its work, and `fgraph land`
lands it. `fgraph release` prints the next `v*` version of `main`, from the
work completed since the last one, and why; `--yes`, `--patch`, `--minor` or `--version` tag it; with `delivery.bump` set to a command that
takes `{version}`, it runs the command and commits what it changed first, so
the tag sits on the commit that names the version. With `delivery.install` set
to a command, a landing and a release each end by running it, and a failure
undoes neither; `delivery.install_at` set to `release` (the default is
`landing-and-release`) runs it at a release alone. `fgraph config` shows the configuration
and sets a key of it. `config_set` of the tools refuses the held keys
(`development.approver`, `development.gate`, `delivery.push`, `delivery.bump`
and `delivery.install`). A work item, and a Feature, keeps the findings,
decisions and deviations noted on it with `fgraph note`, in any state, and
`fgraph show` lists them; a work item and a Task of it also take a progress
line, where the work stands, which `fgraph show` lists too. `fgraph knowledge` lists the lines of the whole
record. The closing of a completed Story, Bug or
Upkeep is answered with `fgraph verify`: yes or no, with what the run of its
criterion printed, which `fgraph show` lists; a no files a Bug that amends it.
`fgraph show` of a completed work item ends with the six steps of done,
merged, tests, record, tagged, pushed, installed, each yes, no or off as git and the
configuration say, and its JSON holds them under `done`; the show writes nothing,
reads tests from the gate of the configuration as it is now and pushed from the
last fetch or push. A term of the project, a word with what it
means, is added with `fgraph add term`, listed by `fgraph terms`, the terms of the project apart from those of the process, and shown by
`fgraph show` of its name. `fgraph about` answers what an item is linked to: it
lists the Feature, the work items, the terms and the knowledge lines of a work
item or a Feature, each under its relation; a term lists the types of its module
with their bases, their fields and the members of an Enum. `fgraph graph` exports
the nodes (items, criteria, terms, lines and files) and the typed edges of the whole
record as JSON.

| Part                            | State                                                    |
| ------------------------------- | -------------------------------------------------------- |
| the `fgraph` command            | runs, prints its help menu                               |
| the wheel                       | built by `make wheel`, run alone by `make smoke`         |
| where the record lives          | located on every call but `--help` and `fgraph init`     |
| making a record                 | `fgraph init` makes `.fgraph/`, no `mkdir`               |
| the record and its flow         | a work item with its Tasks, from Backlog to Completed    |
| the kinds of work item          | Story, Upkeep, Bug, Spike, Risk                          |
| the level above                 | a Feature groups work items, takes each operation of one |
| the order of the Backlog        | a queue, reordered by `fgraph reorder`, Features too     |
| the relations of a work item    | `--depends-on` it waits for, `--filed-during` it found,  |
|                                 | `--amends` the completed one it changes, `fgraph remove` |
|                                 | `--superseded-by` the one that replaces it               |
| the wording of a work item      | `fgraph amend` in Backlog: parent too, a Feature's too   |
| a change once started           | `fgraph amend --deviation`, the part and its line        |
| the wording of a Task           | `fgraph amend T-0001` in Backlog                         |
| the complexity of a work item   | `--complexity low`, `medium` or `high`, on add and amend |
| criterion a work item realizes  | `--realizes N` beside `--parent`, on add and amend       |
| git                             | every write of the record committed, unless turned off   |
| the layers of a record          | `.fgraph/config.toml`: commits on, development off       |
| the configuration               | every key shown and set by `fgraph config`               |
| the archive of an old board     | `archive.board` points at it, `fgraph show` names an id  |
| the knowledge of an item        | lines noted by `fgraph note` on a work item or a Feature |
| the knowledge of the record     | every line listed by `fgraph knowledge`, newest first    |
| the progress of the work        | `fgraph note --progress` on a work item or a Task        |
| the closing of a work item      | `fgraph verify --yes` keeps the yes of a completed one   |
|                                 | `--no` keeps the no and files a Bug that amends it       |
| the development                 | once enabled: start branches, `fgraph land` lands        |
| the commits of main in a branch | `fgraph sync` merges `main` into a started branch        |
| the release of the trunk        | `fgraph release` prints the next `v*`; `--yes` or `--minor` tags |
| the links of an item            | `fgraph about` lists every relation, both sides, by id   |
| the brief of a work item        | `fgraph brief` prints it whole, as text or as JSON       |
| the commit of a Task            | `fgraph commit` commits the files its brief names        |
| the scope of a path             | `fgraph scope` exits 0 if the brief names a path, else 1 |
| the /goal line of Features      | `fgraph goal ID [ID ...]` prints it, for a developer     |
| the export of the record        | `fgraph graph` prints its nodes and edges as JSON        |
| the counterparts in a tracker   | `fgraph tracker plan` prints one line per item, no call unless tracker.team is set  |
|                                 | `fgraph tracker push` creates them and brings them in step |
| the changes made in the tracker | `fgraph tracker drift` prints one line per drift and per item tagged fgraph that no record item names, writes nothing |
|                                 | `fgraph tracker pull` takes an edited title and description, puts them back or lists them, by `tracker.resolution-text`; removes an item moved to the removed state and blocks or unblocks a started one by its blocked tag, naming who and when; puts back or lists any other state; lists each new item of the tracker with its `fgraph add` line, writing nothing |
| the tools of an agent session   | `fgraph mcp` serves them over stdio, no shell            |
| the ontology                    | started: terms, related by is-a and part-of              |
| flowgraph tracking its own work | its Stories are in `.fgraph/` since 0.4.0                |

The model of the record -- its item types, states and rules -- is
`docs/domain-model.md`. flowgraph keeps its own work in `.fgraph/`, with the
development turned on: run `uv run fgraph status` in the checkout to see what
is next.

## Use

`make install` in a checkout puts its `fgraph` on the path of every repository.
It builds the wheel, as `make wheel` does, and installs it in a folder of its version,
`~/.local/share/flowgraph/0.59.0`, with `~/.local/bin/fgraph` linked to the latest version; a
version already there is left as it is, so nothing is installed until the version changes, and the
latest five versions are kept. The record of a repository is then made there with `fgraph init`:

```sh
make install    # in the checkout of flowgraph
fgraph init     # in any repository, makes its .fgraph/
```

The reference of every command, with its examples, is [docs/reference.md](docs/reference.md).

## Develop

Needs `uv`, `make` and Python 3.14 (`.python-version`).

```sh
make sync       # create or refresh .venv from uv.lock
make check      # lint, the line limit, typecheck and test
uv run fgraph   # run the command
make wheel      # build the wheel into build/dist/
make smoke      # install the wheel alone and run fgraph and fgraph mcp there
make dist       # check, then the wheel and the sdist of the version of the last v* tag
make bench      # time the five questions across several edges, by hand
```

`make smoke` installs the built wheel alone, into a venv of its own under
`local/state/smoke/`, and runs `fgraph init`, `fgraph add story`, `fgraph status`
and one exchange of `fgraph mcp` there -- initialize, tools/list and a call of the
tool status -- on a record of its own; the status and the exchange must print what
the source prints, and the target fails on the first step that fails. It is of
neither `make check` nor `make deliverables`: the install takes pydantic and
tomli-w from the cache of uv or from the index.

`make help` lists every target.

`make bench` writes a synthetic record of 1,500 Story files in a temporary
directory (`tests/bench/synthetic.py`) and asks each of the five questions of
`fgraph about --through` and `fgraph graph` a hundred times in one process, as a call of `fgraph mcp`
runs fgraph, the import of `flowgraph.cli` left out. It prints the median of each,
read from the files of the record with no index kept (Q-0005), and fails above
`BENCH_MEDIAN_MAX_MS`, the bound set after U-0047 (`make bench BENCH_MEDIAN_MAX_MS=20`
for another). It is not of `make check`: a timing fails on a loaded machine.

`make check` holds every module under `src/` to 250 lines: `make lines`, one
of its checks, names each module above the limit with its lines and fails.
The number is written once, `MAX_LINES` in `mk/python.mk`; the tests are not
counted.

Its lint, `make lint`, runs `ruff check` and `ruff format --check`, so a file
ruff would rewrite fails `make check` by name; `make format` rewrites it.

| Path             | Holds                                                        |
| ---------------- | ------------------------------------------------------------ |
| `.fgraph/`       | the record of flowgraph's own work, written by `fgraph`      |
| `src/flowgraph/` | the package                                                  |
| `tests/`         | the suite                                                    |
| `mk/`            | the Makefile, one module per section                         |
| `build/`         | what a make target produces; removed by `make clean`         |
| `local/`         | machine-local inputs, scratch and tool caches; never tracked |

Each subpackage of `src/flowgraph/` holds one aggregate or one family of
modules that sit beside the aggregates (`command/`, `across/`, `held/`,
`store/`); `cli.py` is the one module beside them, the entrypoint, and
`store_views.py` and `said_warnings.py` hold the parts it calls.

| Subpackage     | Holds                                                                                       |
| -------------- | ------------------------------------------------------------------------------------------- |
| `about/`       | the links of an item, a term or a file                                                      |
| `across/`      | the shells of the aggregates that read others on the store: adds, views and checks by id    |
| `brief/`       | the brief of a work item: the parts a coordinator hands an agent, read and printed          |
| `bug/`         | the Bug kind and its ids                                                                    |
| `command/`     | the commands that write a second aggregate, and the reactions run at one boundary           |
| `context/`     | the status and the open questions under a budget                                            |
| `criterion/`   | the criterion of a work item and its commit                                                 |
| `development/` | branch, commits, scope, gate and the checks of a landing                                    |
| `feature/`     | the Feature, its states, moves and views                                                    |
| `goal/`        | the /goal line of a Feature, worded for a developer to paste                                |
| `graph/`       | the nodes and edges of a record as one document, and the check of its relations at the read |
| `held/`        | the shapes of an item file: its tables, the times it holds, its refusal                     |
| `item/`        | an item's ids and commands by id                                                            |
| `knowledge/`   | the findings, decisions and deviations                                                      |
| `mcp/`         | the tools of fgraph served over stdio                                                       |
| `parent/`      | the Feature a work item is under, or none                                                   |
| `parser/`      | the arguments of the command line and its refusals                                          |
| `record/`      | the location and configuration of a record, and the journal of its writes                   |
| `relation/`    | the relations between work items                                                            |
| `risk/`        | the Risk kind and its ids                                                                   |
| `spike/`       | the Spike kind and its ids                                                                  |
| `status/`      | the status text, the terminal and the watch                                                 |
| `store/`       | the store of a record, its files read and written, and the Backlog queue                    |
| `story/`       | the Story kind, its file and ids                                                            |
| `task/`        | a Task and the Tasks of one work item                                                       |
| `term/`        | a term of the project                                                                       |
| `tracker/`     | the plan of the counterparts of a record in its tracker, their push, drift and pull through its port |
| `upkeep/`      | the Upkeep kind, its file and ids                                                           |
| `work_item/`   | the work item shared by every kind                                                          |

The imports are acyclic per module (pyright, `reportImportCycles`), and
`make check` refuses two subpackages that import each other, read from their
source by `tests/test_subpackage_imports.py` (U-0019); none does.

## License

MIT, see `LICENSE`.
