# Contributing to flowgraph

## Requirements

- `uv`, to make the environment and run the tools.
- `make`, which runs every target below.
- Python 3.14, the version of `.python-version`.

## Set up and run

```sh
make sync       # create or refresh .venv from uv.lock
make check      # lint, the line limit, typecheck and test
uv run fgraph   # run the command
```

## The make targets

`make help` lists every target. These are the ones a contributor uses:

| Target         | What it does                                                          |
| -------------- | --------------------------------------------------------------------- |
| `make sync`    | create or refresh `.venv` and `uv.lock`                               |
| `make check`   | run every check: lint, the line limit, typecheck and test             |
| `make lint`    | `ruff check` and `ruff format --check`, without fixes                 |
| `make format`  | `ruff format` and import ordering, rewriting the files                |
| `make lines`   | fail on a module of `src/` above the line limit, naming it            |
| `make test`    | pytest with doctests, coverage and the 10 slowest                     |
| `make wheel`   | build the wheel into `build/dist/`                                    |
| `make install` | install the built wheel in the folder of its version, unless it is there |
| `make smoke`   | install the wheel alone and run `fgraph` and `fgraph mcp` there       |
| `make dist`    | check, then the wheel and the sdist of the version of the last `v*` tag |
| `make bench`   | time the five questions across several edges, by hand                 |
| `make clean`   | remove `build/`, `local/state/` and the caches; `.venv/` stays        |

### make check

`make check` runs `make lint`, `make lines`, `make typecheck` and `make test`.

- `make lint` runs `ruff check` and `ruff format --check`, so a file ruff
  would rewrite fails `make check` by name; `make format` rewrites it.
- `make lines` holds every module under `src/` to 250 lines: it names each
  module above the limit with its lines and fails. The number is written
  once, `MAX_LINES` in `mk/python.mk`; the tests are not counted.

### make smoke

`make smoke` installs the built wheel alone, into a venv of its own under
`local/state/smoke/`, and runs `fgraph init`, `fgraph add story`,
`fgraph status` and one exchange of `fgraph mcp` there -- initialize,
tools/list and a call of the tool status -- on a record of its own. The status
and the exchange must print what the source prints, and the target fails on the
first step that fails. It is of neither `make check` nor `make deliverables`:
the install takes pydantic and tomli-w from the cache of uv or from the index.

### make bench

`make bench` writes a synthetic record of 1,500 Story files in a temporary
directory (`tests/bench/synthetic.py`) and asks each of the five questions of
`fgraph about --through` and `fgraph graph` a hundred times in one process, as
a call of `fgraph mcp` runs fgraph, the import of `flowgraph.cli` left out. It
prints the median of each, read from the files of the record with no index kept
(Q-0005), and fails above `BENCH_MEDIAN_MAX_MS`, the bound set after U-0047
(`make bench BENCH_MEDIAN_MAX_MS=20` for another). It is not of `make check`: a
timing fails on a loaded machine.

## Install your checkout

`make install` builds the wheel, as `make wheel` does, and installs it in a
folder of its version, `~/.local/share/flowgraph/<version>`, with
`~/.local/bin/fgraph` linked to the latest version. A version already there is
left as it is, so nothing is installed until the version changes, and the
latest five versions are kept.

## A change lands through a work item

flowgraph keeps its own work in `.fgraph/` since 0.4.0, with the development
turned on: run `uv run fgraph status` in the checkout to see what is next. A
change is a work item of that record: it is started, which makes its branch
in a worktree of its own, worked in Tasks, each with a check, and landed on
`main` with `fgraph land`. The model of the record -- its item types, states
and rules -- is [docs/domain-model.md](docs/domain-model.md).

## Layout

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
