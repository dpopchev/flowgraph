# flowgraph

flowgraph keeps the record of a project's work. It enforces an agile flow --
work is planned, done and landed in small steps, each one a checked move -- and
it builds the ontology of the project on the way: its terms and how they relate.

It is for a developer, or a developer with an AI agent, who wants the plan, the
checks and the decisions of a project kept in plain files next to its code. Its
command is `fgraph`. The record is a folder of TOML files tracked by git, so git
is its history and its backup.

Status: alpha; commands and file formats may still change.

## Installation

You need git, `make`, [uv](https://docs.astral.sh/uv/) and Python 3.14. Then:

```sh
git clone https://github.com/dpopchev/flowgraph
cd flowgraph
make install    # builds the wheel and puts fgraph on your path
fgraph --version
```

`fgraph` makes a commit for every write of the record, so git needs a
`user.name` and a `user.email`. The folder `make install` writes to and the
other targets are in [CONTRIBUTING.md](CONTRIBUTING.md).

## Features

fgraph does six things. Each line says what you can do and links to where it is shown.

- [Plan and deliver](docs/guides/plan-and-deliver.md): plan a Feature in work items and Tasks with a check each, work them on a branch of their own, land them and verify them.
- [Knowledge and decisions](docs/guides/knowledge-and-decisions.md): keep a finding or a decision on a work item and see it again with each file it governs.
- [Vocabulary and business model](docs/guides/vocabulary-and-business-model.md): name the words of a business, write a workflow with who does each step, and read it back in order.
- [In sync with the code](docs/guides/in-sync-with-the-code.md): list the words of the record that no module is named after, and the packages that no word names.
- [Working with AI agents](docs/guides/working-with-ai-agents.md): hand a work item to an agent as a brief, and give it fgraph as tools.
- [Teams and releases](docs/guides/teams-and-releases.md): compute the next version of `main` from the work completed, tag it, and share the record of a team through git.

Beyond the six, `fgraph about TERM --domains` reads a term across the code and the text of a
repository: where each domain defines it, a module with its class and fields or a folder of text
files with its headings and labels, its states with the commands that run them, and what relates it
to other terms; with no term it lists the shapes that two domains hold under different
names.

## Usage

Everything below runs in order, in one shell, in an empty directory, and a test
runs it: the lines after `#` are what each command prints. A work item is one
unit of work, of one of five kinds:

- a Story adds a behavior;
- an Upkeep changes the inside and keeps every behavior;
- a Bug fixes a behavior that is wrong;
- a Spike answers a question;
- a Risk watches for what may go wrong.

A Feature groups work items under one goal. A work item is done in Tasks: a Task
is one step with a check, a command that must pass.

### Plan a Story and its Task

`fgraph init` makes the record. Turning the development on gives each work item
a branch of its own. A term is a word of the project with its meaning; the
Story is tagged with it. The Story states one criterion, with a Given, a When and
a Then, and its Task names the file it makes and the check that proves it.

```sh
git init -q -b main
fgraph init
# record: <path>/.fgraph
# gitignore: added /local/ to <path>/.gitignore
# fgraph delivery prints what each command of the record runs
fgraph config set development.enabled true
# set development.enabled = true
fgraph add term greeting --means "the one line hello.sh prints"
# added greeting
fgraph add story "Raise the greetings hello.sh prints from none to one" \
  --given "a checkout" --when "sh hello.sh runs" --then "it prints hello" --about greeting
# added S-0001
fgraph add task "Add hello.sh, which prints hello" --parent S-0001 \
  --output "created: hello.sh" --check "sh hello.sh"
# added T-0001 to S-0001
fgraph show S-0001
# S-0001  Raise the greetings hello.sh prints from none to one
#   bucket       backlog
#   about        greeting
#   given        a checkout
#   when         sh hello.sh runs
#   then         it prints hello
# Tasks (1)
#   T-0001  Add hello.sh, which prints hello
#     expected output  created: hello.sh
#     check            sh hello.sh
```

### Work it and land it

Starting the Story makes the branch `wi/S-0001-hello` in a worktree, a second
folder of the same repository beside the checkout, and the work is done there.
A Task is completed at a commit, and `fgraph complete` runs its check. Landing
is the merge of that branch into `main`, the shared branch.

```sh
fgraph start S-0001 --slug hello
# started S-0001
# branch wi/S-0001-hello in <path>
cd "../$(basename "$PWD").worktrees/S-0001-hello"
fgraph start T-0001
# started T-0001 of S-0001
printf 'echo hello\n' > hello.sh
fgraph commit T-0001 --message "feat: add hello.sh"
# hello
# committed T-0001 of S-0001 at <sha>
fgraph complete T-0001 --commit "$(git rev-parse --short HEAD)"
# hello
# completed T-0001 of S-0001 at <sha>
cd - > /dev/null
fgraph land S-0001 --message "feat: hello.sh prints hello" 2>&1
# landed S-0001 at <sha>
# run: sh hello.sh runs -> it prints hello
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
```

### Verify it and compute the next release

Landing prints the When of the Story: whoever closes it runs that and answers
`fgraph verify` with yes or no. Then `fgraph release` prints the next version of
`main` from the work completed since the last tag, and why. With no flag it tags
nothing; `--yes` tags it.

```sh
sh hello.sh
# hello
fgraph verify S-0001 --yes "sh hello.sh printed hello"
# verified S-0001
fgraph release
# next v0.1.0 (minor: S-0001 is a Story); tag with --yes, --patch, --minor or --version
```

### Keep a decision that governs a file

A knowledge line is a note kept on a work item: a finding, a decision or a
deviation. A decision noted with `--governs` rules a file, and is shown with
that file from then on.

```sh
fgraph note S-0001 --decision "hello.sh prints one line and nothing else" \
  --governs hello.sh --about greeting
# noted S-0001
fgraph about hello.sh
# Governed by
#   decision  <date> UTC  S-0001#1  hello.sh prints one line and nothing else
# S-0001  <sha>  Raise the greetings hello.sh prints from none to one
#   T-0001  <sha>  Add hello.sh, which prints hello
# terms (1)
#     greeting  (S-0001)
```

### Name a term and read its links

Terms are the vocabulary of the project, and `is-a` and `part-of` relate them.
`fgraph about` lists what a term is linked to: its meaning, its relations, the
work items, the knowledge lines and the files.

```sh
fgraph add term output --means "what a script prints"
# added output
fgraph relate greeting is-a output
# related greeting is-a output
fgraph about greeting
# greeting
#   means  the one line hello.sh prints
#   is a  output
#   added  <date> UTC
#   items  S-0001
#   knowledge
#     decision  <date> UTC  S-0001#1  hello.sh prints one line and nothing else  (about greeting)  (governs hello.sh)
#   files (1)
#     hello.sh  (S-0001)
```

### Read the brief an agent gets

The brief of a work item is what an agent is handed to work it: the item, its
Tasks with their checks, its terms and the lines that govern the files it
changes.

```sh
fgraph brief S-0001
# S-0001  Raise the greetings hello.sh prints from none to one
#   bucket       completed
#   commit       <sha>
#   verified     yes  <date> UTC  sh hello.sh printed hello
#   about        greeting
#   given        a checkout
#   when         sh hello.sh runs
#   then         it prints hello
# Tasks (1)
#   T-0001  Add hello.sh, which prints hello
#     bucket           completed
#     commit           <sha>
#     expected output  created: hello.sh
#     check            sh hello.sh
# Knowledge (1)
#   decision  <date> UTC  S-0001#1  hello.sh prints one line and nothing else  (about greeting)  (governs hello.sh)
# Governed by
#   decision  <date> UTC  S-0001#1  hello.sh prints one line and nothing else
# Terms (1)
#   greeting  the one line hello.sh prints
```

### With Claude Code

This needs Claude Code, so a test does not run it. `fgraph mcp` serves the
commands of fgraph as tools to an agent session; give it to Claude Code from the
repository:

```bash
claude mcp add fgraph -- fgraph mcp
```

### With Azure DevOps

This needs an Azure DevOps organization, so a test does not run it. `fgraph
tracker plan` prints the counterpart each item would have in the tracker, and
`fgraph tracker push` creates them. An agent session may push too, with the
tool tracker_push of `fgraph mcp`, unless you set `tracker.approver` to
`developer`. The plan needs the tracker name and the
type and state of the items the record holds. The push needs the organization,
the project, the area and iteration paths and the file holding your token too,
which stays out of the record. Each exits 2, naming the first key it lacks.
The area and iteration may come from `tracker.team` instead: with it set and
either key unset, the plan then reads the team's default ones from Azure
DevOps, and it needs the token too. The values are examples; the keys are
described in [docs/reference.md](docs/reference.md). Where main takes pull
requests alone, `fgraph config set delivery.main pull-request` and then
`fgraph record push` carry the commits of the record to it by one pull request;
`fgraph land` carries the completion of a work item the same way, in place of
its pushes of main. Once pushed, `fgraph tracker drift` lists what changed in
the tracker, and `fgraph tracker pull` shows each drift it asks as its two
values, answered by `--keep` or `--take`; the section [a drift the pull
asks](docs/guides/teams-and-releases.md#a-drift-the-pull-asks) of the guide
shows one.

```bash
fgraph config set tracker.name azure-devops
fgraph config set tracker.organization my-org
fgraph config set tracker.project my-project
fgraph config set tracker.type-feature Epic
fgraph config set tracker.type-story Issue
fgraph config set tracker.type-bug Bug
fgraph config set tracker.type-spike Task
fgraph config set tracker.type-upkeep Task
fgraph config set tracker.type-risk Issue
fgraph config set tracker.state-backlog "To Do"
fgraph config set tracker.state-in-progress Doing
fgraph config set tracker.state-completed Done
fgraph config set tracker.state-removed Removed
fgraph config set tracker.area my-project
fgraph config set tracker.iteration "my-project\Sprint 1"
fgraph config set tracker.token-file ~/.config/fgraph/azure-token
fgraph tracker plan
fgraph tracker push
```

## Documentation

- [docs/guides/plan-and-deliver.md](docs/guides/plan-and-deliver.md): plan a Feature of two work items, work them, land them and verify them, from an empty directory to the Feature completed.
- [docs/guides/knowledge-and-decisions.md](docs/guides/knowledge-and-decisions.md): keep a finding or a decision beside the file it governs, from an empty directory to a decision replaced.
- [docs/guides/vocabulary-and-business-model.md](docs/guides/vocabulary-and-business-model.md): name the words of a business and write a workflow, from an empty directory to a workflow read in order.
- [docs/guides/in-sync-with-the-code.md](docs/guides/in-sync-with-the-code.md): list the words the code lacks and the packages no word names, from a gap to no gap left.
- [docs/guides/working-with-ai-agents.md](docs/guides/working-with-ai-agents.md): hand a work item to an agent and check what it did, from a brief read to a landing verified.
- [docs/guides/teams-and-releases.md](docs/guides/teams-and-releases.md): share a record between people, compute and tag the next version, and what needs Azure DevOps.
- [docs/agents.md](docs/agents.md): give `fgraph mcp` to an agent session and the tools it serves.
- [docs/quickstart.md](docs/quickstart.md): from an empty directory to a work item landed and verified.
- [docs/lifecycle.md](docs/lifecycle.md): the states, moves and attributes of a Feature, a work item and a Task, and the forms of a criterion.
- [docs/reference.md](docs/reference.md): every command of fgraph, with its examples.
- [docs/domain-model.md](docs/domain-model.md): the model of the record, its item types, states and rules.

## Contributing

```sh
make sync       # create or refresh .venv from uv.lock
make check      # lint, the line limit, typecheck and test
uv run fgraph   # run the command from the checkout
```

The targets, the layout of `src/` and how a change lands are in
[CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT, see `LICENSE`.
