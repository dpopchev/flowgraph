# Working with AI agents

This guide is for a person who has never seen fgraph and has read nothing else. It takes some
fifteen minutes. Each command is typed in order, in one shell, and the lines under it are what it
prints. Where a command prints more than the guide shows, the guide keeps the lines that matter, in
their order. Where a command exits with a status other than 0, the last line under it says so, as
`# (exit 1)`: your shell does not print that line. A test runs the commands as written.

In the example you play the AI agent: you type what the agent would run. A block fenced `bash` or
`text` needs a session of a real agent, and the sentence above it says so.

## The problem

An AI coding agent starts each session with no memory of what was decided. It changes files nobody
asked it to change. And it says it is done when it is not.

A use case: the owner of a coffee bar asks a developer for a menu that prints each drink with its
price. The developer hands the work to an agent. A week before, the owner decided that the menu
prints one drink a line, its name and then its price. The agent was never told. It writes a menu
that prints a table, it edits the price list on the way, and it reports "done". Nobody had run the
menu. Had the agent started from the work and the decision, been unable to commit a file the work
does not name, and been unable to say done before a command proved it, each of the three would
have stopped at once.

fgraph keeps a record, next to the code. The record is a folder of plain files that git tracks, so
git is its history. In it, work is cut into small pieces:

- a work item is one unit of work, and a Story is the kind that adds a behavior, with a criterion of
  three parts: a Given (where you start), a When (what you run) and a Then (what you see);
- a Task is one step of a work item, with a check: a command that must pass.

fgraph gives an agent five things:

- a brief: what the agent is handed to work an item, which is the item, its Tasks with their checks,
  the words it uses and the decisions that govern its files;
- a scope: each Task names the files it changes, and a file it does not name is refused when the
  agent commits;
- a check, so that "done" is a command that passed and not a claim;
- the name of the agent on the item, so that several agents work side by side;
- the same as tools, through MCP, the Model Context Protocol, which is how an agent session calls a
  program.

## When to use it

- You hand work to an AI agent and want it to start from what was decided.
- Two or more agents work in one repository, each on an item of its own.
- You want to read, after the agent, what it changed and whether its checks passed.
- You use Claude Code or another agent that runs shell commands or calls MCP tools.

## When not to use it

- To run an agent. fgraph starts no agent and calls no model. You start the agent, and it runs the
  commands of fgraph.
- To stop an agent from writing a file. The agent can write any file. fgraph refuses to commit a
  file the brief does not name.
- For a one-line change that you make yourself.

Nor does fgraph stand between an agent and git. In a test of this guide,
`test_a_plain_git_commit_is_not_stopped_and_fgraph_complete_and_land_catch_it_later`, a plain
`git commit` exits 0, with a file the brief does not name and with a check that fails. Two commands
catch both later: `fgraph complete`, which closes a Task at its commit, and `fgraph land`, which
merges the work of an item into `main`, the shared branch. `fgraph complete` refuses to close a Task
at a commit that changed a file the brief does not name, or at a commit where the check fails.
`fgraph land` refuses to merge the work into `main` while a Task is not completed. They judge only
the commit they are given: a plain commit that took a wrong file stays in the history of the branch
when a later commit mends it, and the message of a plain commit carries no id of the item or the
Task, which `fgraph commit` adds.

## Before the first command

You need git 2.28 or later, with a `user.name` and a `user.email`, since fgraph commits each write
of the record. You need fgraph on the path: the installation is in
[README.md](../../README.md#installation). In this guide the checkout is the folder you type in,
the one `git init` makes.

## The example: a menu made by two agents

The bar wants `sh menu.sh` to print `espresso 3`. One agent, claude-a, writes the menu. Another,
claude-b, writes the price list at the same time. You are the developer in steps 1 to 3, the agent
claude-a in steps 4 to 6, and the developer again in step 7.

### Step 1: plan the work

A record lives in a git repository, so git comes first. Turning on `development` gives each work
item a branch of its own, and a Task is completed only when its check passes.

A term is a word of the project with its meaning. A decision noted on an item with `--governs`
rules a file, and `--mark standing` keeps it in force until a later line replaces it. The decision
below is the one the owner made.

Each Task names the file it makes after `--output`. That is its scope: the files the agent may
commit for it.

```sh
git init -q -b main
fgraph init
# record: <path>/.fgraph
# gitignore: added /local/ to <path>/.gitignore
# fgraph delivery prints what each command of the record runs
fgraph config set development.enabled true
# set development.enabled = true
fgraph add term menu --means "the drinks of the bar, each with its price"
# added menu
fgraph add story "Raise the drinks the menu shows from none to one" \
  --given "a checkout" --when "sh menu.sh runs" --then "it prints espresso 3" --about menu
# added S-0001
fgraph add task "Add menu.sh, which prints espresso 3" --parent S-0001 \
  --output "created: menu.sh" --check "sh menu.sh | grep -qx 'espresso 3'"
# added T-0001 to S-0001
fgraph note S-0001 --decision "the menu prints one drink a line, its name then its price" \
  --governs menu.sh --about menu --mark standing
# noted S-0001
fgraph add story "Raise the prices the bar lists from none to one" \
  --given "a checkout" --when "cat prices.txt runs" --then "it prints espresso 3" --about menu
# added S-0002
fgraph add task "Add prices.txt, which lists espresso 3" --parent S-0002 \
  --output "created: prices.txt" --check "grep -qx 'espresso 3' prices.txt"
# added T-0002 to S-0002
```

### Step 2: hand each item to an agent

Starting an item makes its branch, in a worktree: a second folder of the same repository, beside
the checkout, where the work is done. Each agent has a worktree of its own, so two agents never
write the same folder. The checkout stays on `main`.

`--agent` puts the name of the agent on the item when it starts, and `--slug` names its branch.
`fgraph hand` does the same for an item already started, and replaces the name it held. It writes
in the worktree of the item.

```sh
fgraph start S-0002 --slug prices --agent claude-b
# started S-0002
# branch wi/S-0002-prices in <path>
fgraph start S-0001 --slug menu
# started S-0001
# branch wi/S-0001-menu in <path>
cd "../$(basename "$PWD").worktrees/S-0001-menu"
fgraph hand S-0001 --agent claude-a
# handed S-0001 to claude-a
```

### Step 3: tell your own agent

In a real project you start the agent in the worktree of the item and tell it where to begin. This
needs an agent session, so a test does not run it. Paste a prompt of this kind, with the id of your
item:

```text
Work S-0001 of this repository. Run fgraph context, then fgraph brief S-0001, and do only what its Tasks name.
Commit with fgraph commit and close each Task with fgraph complete. Say it is done only when fgraph complete passed.
```

To give the agent fgraph as tools in place of a shell, add the server to its session. This needs an
agent session, so a test does not run it. With Claude Code, run it from the repository:

```bash
claude mcp add fgraph -- fgraph mcp
```

The agent then calls the tools `context`, `brief`, `commit` and `complete` where you typed the
commands. [Agents](../agents.md) lists every tool.

In this guide you are the agent, so type what it would run.

### Step 4: start from the record

An agent has no memory, so it first asks the record. `fgraph context` prints the status of all work,
the words of the project and the standing decisions, each with the files it governs. The status
shows both agents at work.

```sh
fgraph context
# In Progress (2)
#   S-0001  0/1 T  [claude-a]  Raise the drinks the menu shows from none to one
#   S-0002  0/1 T  [claude-b]  Raise the prices the bar lists from none to one
# project: menu
# S-0001#1  menu.sh  menu  the menu prints one drink a line, its name then its price
```

### Step 5: read the brief

`fgraph brief` prints what the agent is handed to work S-0001: the item with its agent, its Task and
the check of it, the decision with the file it governs, the worktree, and the meaning of each word.

```sh
fgraph brief S-0001
# S-0001  Raise the drinks the menu shows from none to one
#   bucket       in-progress
#   agent        claude-a
#   about        menu
#   given        a checkout
#   when         sh menu.sh runs
#   then         it prints espresso 3
# Tasks (1)
#   T-0001  Add menu.sh, which prints espresso 3
#     expected output  created: menu.sh
#     check            sh menu.sh | grep -qx 'espresso 3'
# Knowledge (1)
#   decision  <date> UTC  S-0001#1  the menu prints one drink a line, its name then its price  (standing)  (about menu)  (governs menu.sh)
# Worktree
#   branch       wi/S-0001-menu
#   path         <path>
# Governed by
#   decision  <date> UTC  S-0001#1  the menu prints one drink a line, its name then its price  (standing)
# Terms (1)
#   menu  the drinks of the bar, each with its price
```

### Step 6: work inside the scope

Starting the Task fixes its scope: the files its title, its expected output and its description
name. `fgraph scope` answers by its exit status whether the brief names a file: 0 for yes, and 1
for no, with one line saying so.

```sh
fgraph start T-0001
# started T-0001 of S-0001
fgraph scope menu.sh
fgraph scope notes.txt
# fgraph: notes.txt is out of the brief: T-0001 of S-0001 does not name it
# (exit 1)
```

Now write the menu with the wrong price. `fgraph commit` runs the check of the Task first. The check
fails, so fgraph refuses the commit and nothing is committed. The agent cannot call the Task done.

```sh
printf 'echo espresso 4\n' > menu.sh
fgraph commit T-0001 --message "feat: add menu.sh"
# fgraph: error: T-0001 cannot commit: its check "sh menu.sh | grep -qx 'espresso 3'" exited with status 1
# (exit 2)
```

Write the right price, and a file nobody asked for. Before it commits, an agent asks which files it
changed that the brief does not name. Then it commits, and fgraph refuses the file. fgraph did not
stop you from writing `notes.txt`: it refuses to commit it.

```sh
printf 'echo espresso 3\n' > menu.sh
printf 'the menu is done\n' > notes.txt
fgraph brief S-0001 --not-named
# notes.txt
fgraph commit T-0001 --message "feat: add menu.sh"
# fgraph: error: T-0001 cannot commit: its brief does not name notes.txt -- nothing is committed; take each back or have the brief name it
# (exit 2)
```

Take the file back. The commit passes its check, and `fgraph complete` closes the Task at that
commit. It runs the check again.

```sh
rm notes.txt
fgraph commit T-0001 --message "feat: add menu.sh"
# committed T-0001 of S-0001 at <sha>
fgraph complete T-0001 --commit "$(git rev-parse --short HEAD)"
# completed T-0001 of S-0001 at <sha>
```

### Step 7: check the work

The agent says it is done. You do not take its word. Go back to the checkout of `main`. Landing is
the merge of the branch of the item into `main`, the shared branch, and it completes the item. It
prints the When and the Then of the criterion: that is what you run, and you answer with
`fgraph verify`, yes or no.

```sh
cd - > /dev/null
fgraph land S-0001 --message "feat: menu.sh prints espresso 3"
# landed S-0001 at <sha>
# run: sh menu.sh runs -> it prints espresso 3
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
sh menu.sh
# espresso 3
fgraph verify S-0001 --yes "sh menu.sh printed espresso 3"
# verified S-0001
```

Then read what landed. `fgraph status` shows S-0001 completed and S-0002 still in the hands of
claude-b. `fgraph about menu.sh` lists the decision that governs the file and the item and Task that
changed it.

```sh
fgraph status
# In Progress (1/3)
#   S-0002  0/1 T  0d  [claude-b]  Raise the prices the bar lists from none to one
# Completed (1)
#   S-0001  <sha>  Raise the drinks the menu shows from none to one
fgraph about menu.sh
# Governed by
#   decision  <date> UTC  S-0001#1  the menu prints one drink a line, its name then its price  (standing)
# S-0001  <sha>  Raise the drinks the menu shows from none to one
#   T-0001  <sha>  Add menu.sh, which prints espresso 3
```

## What you have now

- Two items, each handed to an agent by name and worked in a worktree of its own.
- A brief that held the decision, the check and the words, read before any file was written.
- A wrong price and a file nobody asked for, both refused at the commit.
- A Task closed only by a check that passed, and a landing you ran and answered yourself.

## Read next

- [Plan and deliver](plan-and-deliver.md): cut a Feature (a goal of several work items) into work
  items and Tasks, and land them.
- [In sync with the code](in-sync-with-the-code.md): list the words the code lacks.
- [fgraph brief](../reference.md#fgraph-brief): the brief, and `--not-named`.
- [fgraph hand](../reference.md#fgraph-hand) and [fgraph start](../reference.md#fgraph-start): the
  name of the agent on an item.
- [fgraph scope](../reference.md#fgraph-scope) and [fgraph commit](../reference.md#fgraph-commit):
  what the brief names and what a commit refuses.
- [fgraph complete](../reference.md#fgraph-complete): what closes a Task.
- [fgraph context](../reference.md#fgraph-context): what a session reads first.
- [fgraph mcp](../reference.md#fgraph-mcp) and [Agents](../agents.md): the server and the list of
  its tools.
- [fgraph land](../reference.md#fgraph-land) and [fgraph verify](../reference.md#fgraph-verify):
  the landing, and the answer of a criterion.
- [Vocabulary and business model](vocabulary-and-business-model.md): the words of a project.
