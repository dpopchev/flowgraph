# Plan and deliver

This guide is for a person who has never seen fgraph and has read nothing else. It takes some ten
minutes. Type each command in order, in one shell. The lines under a command are what it prints.
Where a command prints more than the guide shows, the guide keeps the lines that matter, in their
order. Where fgraph refuses a command, the guide shows the lines it prints and then the line
`# (exit 2)`, which is its status: your shell does not print that line. A test runs the commands as
written.

## The problem

Work is done in a heap. Nobody can say what is done, what waits for what, or whether a change was
checked before it went in.

A use case: the owner of a coffee bar asks a developer for a menu that shows each drink with its
price. The developer starts on the menu and on the prices together. Half way, the owner has not said
which price is right, and the work stops. Days later the prices are half moved, the menu prints a
wrong one, and the change is merged because it looked finished. Had the work been cut in small steps,
each with a command that proves it, the wrong price would have stopped the step that held it, and the
wait would have been written down.

fgraph keeps a record, next to the code. The record is a folder of plain files that git tracks, so
git is its history. In it you write a plan, work it and land it:

- a Feature is a goal, and it holds the criteria, each what a person sees once the work is done,
  that say when it is reached;
- a work item is one unit of work toward a criterion, of one of five kinds, told below;
- a Task is one step of a work item, with a check: a command that must pass.

Work goes on a branch of its own, and a work item is merged into the shared branch, `main`, only when
its Tasks passed their checks. To land a work item is to merge it. Then someone runs what the work
item promised and answers yes or no.

## The five kinds of work item

Each work item has one kind, and the kind says what the work is for.

| Kind | It fits this work | In the coffee bar |
|---|---|---|
| Story | adds a behavior that a person can run and see | a customer reads the menu |
| Upkeep | changes the inside and keeps every behavior | the prices move to a file and the menu prints the same |
| Bug | fixes a behavior that is wrong | the menu prints espresso twice |
| Spike | answers a question before you choose a way | do the orders go on paper or in an app |
| Risk | watches for what may go wrong and has not | if the one barista is ill, then no drink is made |

The example below uses the first two, a Story and an Upkeep, under one Feature.

## When to use it

- A goal takes more than one step, and the steps wait on each other.
- Work stops now and then, and someone must see what it waits for.
- A change should reach `main` only when a command has proved it.
- More than one person, or an AI agent, works in the same repository.

## When not to use it

- For a one-line change you will not come back to.
- To keep the time of people. fgraph holds no hours worked and no deadlines.

## Before the first command

You need git 2.28 or later, with a `user.name` and a `user.email`, since fgraph commits each write
of the record. You need fgraph on the path: the installation is in
[README.md](../../README.md#installation).

## The example: the menu of a coffee bar

The bar wants `sh menu.sh` to print `espresso 3`. Then the price moves out of the script into a file,
and the menu prints what it did before. That is one Feature with two work items.

### Step 1: make the record

A record lives in a git repository, so git comes first. The second command makes the record, and the
third turns the development on: from then on each work item gets a branch of its own, and a Task is
done only when its check passes.

```sh
git init -q -b main
fgraph init
# record: <path>/.fgraph
# gitignore: added /local/ to <path>/.gitignore
# fgraph delivery prints what each command of the record runs
fgraph config set development.enabled true
# set development.enabled = true
```

### Step 2: plan the Feature

A term is a word of the project with its meaning. Tag each item with the terms it is about, so a
reader of the record knows what the item concerns.

A Feature has a title and one or more criteria. A criterion is what a person sees once the work is
done. This Feature has two. The first is for the Story, which adds the menu. The second is for the
Upkeep, which moves the prices. A work item names the criterion it answers with `--realizes`.

Each work item states its own criterion in three parts: a Given (where you start), a When (what you
run) and a Then (what you see). The Upkeep also waits for the Story: `--depends-on` says it cannot
start until the Story is completed.

A Task names the file it makes and the check that proves it. The check must fail before the work, or
it proves nothing. Here `menu.sh` does not exist yet, so the first check fails now.

```sh
fgraph add term menu --means "the drinks of the bar, each with its price"
# added menu
fgraph add feature "A customer reads the drinks of the bar and their prices" \
  --criterion "A customer runs sh menu.sh and reads each drink with its price" \
  --criterion "The bar keeps its prices in one file, and the menu reads it" --about menu
# added F-0001
fgraph add story "Raise the drinks the menu shows from none to one" \
  --given "a checkout" --when "sh menu.sh runs" --then "it prints espresso 3" \
  --parent F-0001 --realizes 1 --about menu
# added S-0001
fgraph add task "Add menu.sh, which prints espresso 3" --parent S-0001 \
  --output "created: menu.sh" --check "sh menu.sh | grep -qx 'espresso 3'"
# added T-0001 to S-0001
fgraph add upkeep "Keep the prices of the menu in a file of their own" \
  --given "menu.sh prints espresso 3" --when "sh menu.sh runs" --then "it prints espresso 3 as before" \
  --parent F-0001 --realizes 2 --depends-on S-0001 --about menu
# added U-0001
fgraph add task "Add prices.txt, which menu.sh reads" --parent U-0001 \
  --output "created: prices.txt" --check "test -f prices.txt && sh menu.sh | grep -qx 'espresso 3'"
# added T-0002 to U-0001
fgraph show F-0001
# F-0001  A customer reads the drinks of the bar and their prices
#   bucket       backlog
# Criteria (2), met 0 of 2
#   1  not met  A customer runs sh menu.sh and reads each drink with its price  S-0001
#   2  not met  The bar keeps its prices in one file, and the menu reads it  U-0001
# Work items (2)
#   S-0001  Raise the drinks the menu shows from none to one  backlog
#   U-0001  Keep the prices of the menu in a file of their own  backlog
```

### Step 3: work the Story

Starting the Feature starts its first work item that can start, the Story. The start makes a branch,
`wi/S-0001-menu`, in a worktree: a second folder of the same repository, beside the checkout, where
the work is done. The checkout stays on `main`.

You start a Task, write its work, and `fgraph commit` makes the commit of it. `fgraph complete`
closes the Task at that commit, and runs its check.

```sh
fgraph start F-0001 --slug menu
# started F-0001 with S-0001
# branch wi/S-0001-menu in <path>
cd "../$(basename "$PWD").worktrees/S-0001-menu"
fgraph start T-0001
# started T-0001 of S-0001
printf 'echo espresso 3\n' > menu.sh
fgraph commit T-0001 --message "feat: add menu.sh"
# committed T-0001 of S-0001 at <sha>
fgraph complete T-0001 --commit "$(git rev-parse --short HEAD)"
# completed T-0001 of S-0001 at <sha>
```

### Step 4: land the Story and keep its answer

Landing merges the branch into `main` and completes the work item. It then prints the When and the
Then of the criterion. Run that on `main`, and answer with `fgraph verify`, which keeps the answer
to the criterion: yes or no.

The landing also starts the next work item of the Feature, the Upkeep, since the Story it waited for
is completed.

```sh
cd - > /dev/null
fgraph land S-0001 --message "feat: menu.sh prints espresso 3"
# landed S-0001 at <sha>
# run: sh menu.sh runs -> it prints espresso 3
# started U-0001
# branch wi/U-0001-keep-the-prices-of in <path>
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
sh menu.sh
# espresso 3
fgraph verify S-0001 --yes "sh menu.sh printed espresso 3"
# verified S-0001
```

### Step 5: a work item waits

The owner has not yet said which price is right. The Upkeep cannot go on, and the record should say
so. `fgraph block` marks the work item, with why and on whom it waits. The status shows it, and the
Feature above it, with a `!`.

A Task of a blocked work item cannot start. fgraph refuses it, and the guide shows the refusal: its
error line, then its status.

```sh
cd "../$(basename "$PWD").worktrees/U-0001-keep-the-prices-of"
fgraph block U-0001 --reason "the owner has not said which price is right" --waiting-on "the owner"
# blocked U-0001
fgraph status
# In Progress (0/3)
# ! F-0001  1/2 W  A customer reads the drinks of the bar and their prices
#   waiting on the owner: the owner has not said which price is right
#   ! U-0001  0/1 T  0d  Keep the prices of the menu in a file of their own
#     waiting on the owner: the owner has not said which price is right
#     S-0001  1/1 T  Raise the drinks the menu shows from none to one
fgraph start T-0002
# fgraph: error: T-0002 cannot start: U-0001 is blocked, waiting on the owner: unblock it first
# (exit 2)
```

### Step 6: take it back

The owner answers: the price is 3. `fgraph unblock` takes the work item back, and its Task starts.

```sh
fgraph unblock U-0001
# unblocked U-0001
fgraph start T-0002
# started T-0002 of U-0001
fgraph status
# In Progress (1/3)
#     U-0001  0/1 T  0d  Keep the prices of the menu in a file of their own
```

The heading counts the work items started against `limits.started`, which is 3 when the
configuration leaves it out: `1/3` says one is started of at most three. The `0d` is the whole days
since that work item started.

### Step 7: a check that fails

Type the price wrong, 4 for 3, and the menu prints it. `fgraph commit` runs the check of the Task
first. It fails, so fgraph refuses the commit, and nothing is committed.

Then write the right price. The same command passes, and the Task is completed.

```sh
printf 'espresso 4\n' > prices.txt
printf 'cat prices.txt\n' > menu.sh
fgraph commit T-0002 --message "refactor: read the prices from prices.txt"
# fgraph: error: T-0002 cannot commit: its check "test -f prices.txt && sh menu.sh | grep -qx 'espresso 3'" exited with status 1
# (exit 2)
printf 'espresso 3\n' > prices.txt
fgraph commit T-0002 --message "refactor: read the prices from prices.txt"
# committed T-0002 of U-0001 at <sha>
fgraph complete T-0002 --commit "$(git rev-parse --short HEAD)"
# completed T-0002 of U-0001 at <sha>
```

### Step 8: land the Upkeep and close the Feature

The Upkeep is the last work item of the Feature. When it lands, every criterion of the Feature is
met, and the Feature is completed. The answer to its criterion is the same as before, since an Upkeep
keeps what runs.

```sh
cd - > /dev/null
fgraph land U-0001 --message "refactor: menu.sh reads prices.txt"
# landed U-0001 at <sha>
# run: sh menu.sh runs -> it prints espresso 3 as before
# completed F-0001 at <sha>
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
sh menu.sh
# espresso 3
fgraph verify U-0001 --yes "sh menu.sh printed espresso 3"
# verified U-0001
```

### Step 9: read the end state

The status shows the Feature completed. Its criteria are met, each by its work item.

```sh
fgraph status
# Backlog (0)
# In Progress (0/3)
# Completed (1)
#   F-0001  <sha>  A customer reads the drinks of the bar and their prices
fgraph show F-0001
# F-0001  A customer reads the drinks of the bar and their prices
#   bucket       completed
# Criteria (2), met 2 of 2
#   1  met      A customer runs sh menu.sh and reads each drink with its price  S-0001
#   2  met      The bar keeps its prices in one file, and the menu reads it  U-0001
# Work items (2)
#   S-0001  Raise the drinks the menu shows from none to one  completed
#   U-0001  Keep the prices of the menu in a file of their own  completed
```

## What you have now

- A Feature with two criteria, each met by a work item of its own kind.
- A Story and an Upkeep, each worked on a branch, landed on `main` and answered yes.
- A wait written down and taken back, and a check that refused a wrong price.

## Read next

- [fgraph add](../reference.md#fgraph-add): the options of each kind, such as the observed and the
  expected of a Bug.
- [fgraph start](../reference.md#fgraph-start), [fgraph block](../reference.md#fgraph-block) and
  [fgraph unblock](../reference.md#fgraph-unblock): who can start, and what a block refuses.
- [fgraph commit](../reference.md#fgraph-commit) and
  [fgraph complete](../reference.md#fgraph-complete): the check of a Task, and when it must fail.
- [fgraph land](../reference.md#fgraph-land) and [fgraph verify](../reference.md#fgraph-verify):
  the merge, and the answer of a criterion.
- [fgraph status](../reference.md#fgraph-status): the board, by bucket.
- [Vocabulary and business model](vocabulary-and-business-model.md): the words of a project, and
  a workflow written in order.
- [The features of fgraph](../../README.md#features): the other five pillars, each with a link.
