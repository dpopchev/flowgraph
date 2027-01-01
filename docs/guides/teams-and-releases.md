# Teams and releases

This guide is for a person who has never seen fgraph and has read nothing else. It takes some
fifteen minutes. Each command is typed in order, in one shell, and the lines under it are what it
prints. Where a command prints more than the guide shows, the guide keeps the lines that matter, in
their order. A block fenced `bash` is not run, and the sentence above it says why. A test runs the
rest as written.

## The problem

Several people work in one repository. Ask what the latest release holds and you get three answers.
Nobody can say what is in it, why it has its number, or what is on its way. The list the team keeps
of its work says one thing, and the code another.

A use case: two developers build the menu of a coffee bar's app, and the owner asks whether the
latte is in the build tested last week. One developer says yes. The other says it was planned and
never finished. The board of the team says it is done, and the menu prints no latte. Nobody can say
which number the next build gets, or whether it is a small fix or something new. Had each build been
numbered from the work that was finished and tested, and had the number been stamped on one commit
that every developer can read, the owner's question would have had one answer.

fgraph keeps a record, next to the code. The record is a folder of plain files that git tracks, so
git is its history, and git carries it from one person to the next as it carries the code. No server
of fgraph is needed. The record holds:

- a work item: one unit of work. A Story is the kind that adds a behavior, and an Upkeep is the kind
  that changes the inside and keeps every behavior;
- a Task: one step of a work item, with a check, a command that must pass.

A work item is done on a branch of its own, a line of commits that git keeps. A landing is the merge
of that branch into main, the branch the team shares. A tag is a name git puts on one commit, and
git never moves it. A version is the number of a tag, as v0.2.0: a major, a minor and a patch
number. A remote is a copy of the repository kept where the whole team can reach it, which each
person pushes to and clones from. A tracker is the board that a host keeps, as Azure DevOps does,
where a team lists its work.

For a team, fgraph:

- computes the next version from the work completed since the last tag, and says why;
- tags main with it and pushes the tag to the remote, so that every person reads one number;
- shows what was done per week, and follows the record live;
- keeps the work items of the record and their cards in a tracker in step, on Azure DevOps.

## When to use it

- Several people land work on one main, and must say what a version holds.
- The next version should follow from the work done and answered, not be chosen by hand.
- The team lists its work in Azure DevOps, and that list and the code should agree.
- Your host is Azure DevOps, and it takes changes of main by pull request alone, a proposed change
  that someone reviews before it is merged.

## When not to use it

- For a project of one person who remembers what each version holds.
- To build or publish a release. fgraph makes the tag and pushes it, and ships nothing.
- To host the repository. The team needs a remote it can reach, and git does the carrying.
- For the pull request fgraph opens, or the cards of a tracker, on a host other than Azure DevOps.
  Those two are of Azure DevOps alone. The versions, the tags, the pushes and the record a clone
  reads work with any git host, so a team on another host still uses the rest of this guide.

## Before the first command

You need git 2.28 or later, with a `user.name` and a `user.email`, since fgraph commits each write
of the record. You need fgraph on the path: the installation is in
[README.md](../../README.md#installation).

Each person of a team runs the same fgraph, or a newer one. An fgraph older than a key of the
configuration refuses the whole configuration that holds it.

## The example: a menu shared by two people

The bar wants `sh menu.sh` to print `espresso 3`. The first person plans it, lands it and releases
it, then moves the price into a variable of its own. The second person clones the repository and
reads what the first did.

### Step 1: a place to share, and a record

A team shares a remote. Here the remote is a bare repository: a folder of git with no checkout, that
is, no folder of files to edit, made beside yours. Anyone who can read the folder can clone it. On a
host it would be an address instead.

Everything is made inside a new folder, and `mkdir` refuses a name that is taken, so nothing you
already have is touched. `fgraph init` makes the record. Then two keys of the configuration are set:
the development on, so that each work item has a branch of its own, and `delivery.push`, so that
each landing pushes main to the remote. A term is a word of the project with its meaning, and the
work items below are tagged with it.

```sh
mkdir teams-demo && cd teams-demo
git init -q --bare -b main remote.git
git init -q -b main shop && cd shop
fgraph init
# record: <path>/.fgraph
# gitignore: added /local/ to <path>/.gitignore
# fgraph delivery prints what each command of the record runs
fgraph config set development.enabled true
# set development.enabled = true
fgraph config set delivery.push true
# set delivery.push = true
git remote add origin ../remote.git
git push -q -u origin main
fgraph add term menu --means "the drinks of the bar, each with its price"
# added menu
```

### Step 2: plan the Story and work it

A Story states one criterion in three parts: a Given (where you start), a When (what you run) and a
Then (what you see). Its Task names the file it makes and the check that proves it.

Starting the Story makes its branch in a worktree: a second folder of the same repository, beside
the checkout, where the work is done. The checkout stays on main.

```sh
fgraph add story "Raise the drinks the menu shows from none to one" \
  --given "a checkout" --when "sh menu.sh runs" --then "it prints espresso 3" --about menu
# added S-0001
fgraph add task "Add menu.sh, which prints espresso 3" --parent S-0001 \
  --output "created: menu.sh" --check "sh menu.sh | grep -qx 'espresso 3'"
# added T-0001 to S-0001
fgraph start S-0001 --slug menu
# started S-0001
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

### Step 3: land it and answer

Back in the checkout of main, `fgraph land` merges the branch. Because `delivery.push` is on, it
pushes main to the remote too, and says so. It prints the When and the Then of the criterion: run
that, and keep your answer with `fgraph verify`, yes or no. A release counts the work that has an
answer, and refuses the work that has none, of any kind that takes an answer of `fgraph verify`:
a work item with no answer holds the release. The exception is a Story whose When is the release
command itself, such as `fgraph release --yes`: the release that tags it lets it through, and a
later release names it on a line of its own, without holding the release, until an answer is kept
with `fgraph verify`.

That state is reached with fgraph alone: land a Story whose When is `fgraph release --yes`, then
run `fgraph release --yes`, which tags it and lets it through; land a second Story and answer it
with `fgraph verify`, yes or no; and run `fgraph release`, whose plan names the first Story on a
line of its own with the command that answers it.

```sh
cd - > /dev/null
fgraph land S-0001 --message "feat: menu.sh prints espresso 3"
# landed S-0001 at <sha>
# run: sh menu.sh runs -> it prints espresso 3
# pushed main to origin
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
sh menu.sh
# espresso 3
fgraph verify S-0001 --yes "sh menu.sh printed espresso 3"
# verified S-0001
```

### Step 4: the next version, and the tag

`fgraph release` with no flag prints the next version and why, and tags nothing. A Bug is the kind
that fixes a behavior that is wrong. The version is a minor when a Story or a Bug was completed
since the last tag, and a patch when only other work was. With no tag yet it is v0.1.0. A major is
never computed: you name it, as `--version v1.0.0`.

`--yes` tags the version it printed, on the head of main, and pushes the tag to the remote. Whoever
runs `fgraph release` in the checkout of main may tag, a person or an agent. A record can keep the
tag for a person: with `delivery.approver` set to `developer`, the command refuses to tag until the
person adds `--approved`, a flag that no tool of an agent takes. A tag, once pushed, is never moved:
fgraph refuses a version that exists, and one below the last tag.

`git ls-remote` lists the tags the remote holds, and `cut` keeps their names.

```sh
fgraph release
# next v0.1.0 (minor: S-0001 is a Story); tag with --yes, --patch, --minor or --version
fgraph release --yes
# pushed main to origin
# tagged v0.1.0 at <sha>
# pushed v0.1.0 to origin
# fgraph: warning: nothing was installed: install: off -- fgraph config set delivery.install COMMAND
git ls-remote --tags --refs origin | cut -f2
# refs/tags/v0.1.0
```

### Step 5: a piece of work that adds no behavior

The menu keeps its price in a variable of its own, and prints what it did before. That is an Upkeep.
It is worked and landed as the Story was.

```sh
fgraph add upkeep "Keep the price of the menu in a variable" \
  --given "menu.sh prints espresso 3" --when "sh menu.sh runs" --then "it prints espresso 3 as before" \
  --about menu
# added U-0001
fgraph add task "Put the price of menu.sh in a variable" --parent U-0001 \
  --output "changed: menu.sh" --check "sh menu.sh | grep -qx 'espresso 3' && grep -q '^price=' menu.sh"
# added T-0002 to U-0001
fgraph start U-0001 --slug price
# started U-0001
# branch wi/U-0001-price in <path>
cd "../$(basename "$PWD").worktrees/U-0001-price"
fgraph start T-0002
# started T-0002 of U-0001
printf 'price=3\necho "espresso $price"\n' > menu.sh
fgraph commit T-0002 --message "refactor: keep the price in a variable"
# committed T-0002 of U-0001 at <sha>
fgraph complete T-0002 --commit "$(git rev-parse --short HEAD)"
# completed T-0002 of U-0001 at <sha>
cd - > /dev/null
fgraph land U-0001 --message "refactor: menu.sh keeps the price in a variable"
# landed U-0001 at <sha>
# run: sh menu.sh runs -> it prints espresso 3 as before
# pushed main to origin
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
fgraph verify U-0001 --yes "sh menu.sh printed espresso 3"
# verified U-0001
fgraph release
# next v0.1.1 (patch: U-0001 is an Upkeep); tag with --yes, --patch, --minor or --version
```

The release names a patch, since no behavior was added. It is left untagged here.

### Step 6: what was done

`fgraph flow` counts the work items completed per week, this week first. It reads the clock and
writes nothing. Its cycle times, each the time from a work item's start to its completion, change
from run to run, so only the lines that hold are shown.

```sh
fgraph flow
# throughput, completed per week, last 4 weeks
#   this week  2  terms 1  noted 0  superseded 0
# cycle time, last 10 completed work items
```

`fgraph watch` follows the record live. It prints a frame, waits 5 seconds and prints the next, until
you stop it with Ctrl-C, so a test does not run it. Run it in a second terminal while work goes on:

```bash
fgraph watch
fgraph watch --count 1   # one frame, then it exits
```

### Step 7: a second person reads the same record

The second person clones the remote. The clone holds the code, the record and the tags, since git
carries all three. fgraph needs no server of its own: it reads the files that came with the clone.
`fgraph show` names the version that holds the Story.

```sh
git clone -q ../remote.git ../second
cd ../second
fgraph show S-0001
# S-0001  Raise the drinks the menu shows from none to one
#   bucket       completed
#   verified     yes  <date> UTC  sh menu.sh printed espresso 3
# Done
#   tagged     yes  v0.1.0
#   pushed     yes
```

## What needs a host

The commands above ran against a folder. What follows needs a host, an account on it and a token, so
a test does not run it.

### A main that takes pull requests alone

A host may refuse every direct push of main and take a change by pull request alone. Then `fgraph
land` does not merge on main: with `development.merge` set to `pull-request`, it pushes the branch
of the work item, and once its pull request is merged, the same command completes the work item.
fgraph opens that pull request on Azure DevOps alone. Without a tracker it names the command that
opens it, and leaves it to you. `delivery.main` says how the remote takes main, and `fgraph record
push` carries the commits of the record to it by one pull request. It refuses a commit that changes
a file outside the record. This needs a host that takes pull requests alone, so a test does not run
it:

```bash
fgraph config set delivery.main pull-request
fgraph config set development.merge pull-request
fgraph record push
```

### Azure DevOps

A Feature is a goal that groups work items. A tracker keeps a card for each Feature and each work
item, and the card of a work item is its counterpart. This needs an Azure DevOps organization, so a
test does not run it. The token is a secret, so it stays in a file outside the record, which holds
the path of that file alone:

```bash
fgraph config set tracker.name azure-devops
fgraph config set tracker.organization my-org
fgraph config set tracker.project my-project
fgraph config set tracker.token-file ~/.config/fgraph/azure-token
fgraph tracker plan
fgraph tracker push
fgraph tracker drift
fgraph tracker pull
```

The plan refuses with these keys alone and names the first key it lacks: the type and state of each
kind, and the area and iteration, are set as the section With Azure DevOps of
[README.md](../../README.md#with-azure-devops) shows.

`fgraph tracker plan` prints the counterpart each item would have, and makes no call. `fgraph tracker
push` creates it, with its type, state, tags, area, iteration, title and description, and keeps the
name the tracker gave it in the record. After that, each move of a work item, as a start or a
landing, steps its counterpart. `fgraph tracker drift` lists what someone changed in the tracker
since fgraph wrote it. `fgraph tracker pull` takes a changed title or description into the record
when `tracker.resolution-text` says `tracker`, and writes nothing while it says `ask`, the default. A drift it lists is shown as
its two values, the record's between the lines `<<<<<<< record` and `=======` and the tracker's
between that and `>>>>>>> tracker`, and answered for one run by the command printed under it:
`fgraph tracker pull ID --keep`, which puts the counterpart back, or `--take`, which takes its text.

An agent session pushes with the tool tracker_push of `fgraph mcp` while `tracker.approver` is
`agent`, its default, so a landing through a pull request does not wait for you to type the push.
To keep the push to yourself, set `fgraph config set tracker.approver developer`: the tool then
refuses, naming the key, and you run `fgraph tracker push` on the command line, which pushes under
either value.

fgraph never undoes a move of the record because the tracker was out of reach: the move stands, and
the next push brings the counterpart in step. It never rewrites the title or the description of a
counterpart once created. It never creates or completes a work item from the tracker: a counterpart
that someone added comes back as a line for you to read, and one marked Done as a drift the pull
asks, which only `--keep` answers, as the next section shows.

### A drift the pull asks

A teammate may edit the title of a card while the record holds another. Under `ask`, the default of
`tracker.resolution-text`, `fgraph tracker pull` writes nothing until you answer that drift. This
needs an Azure DevOps organization, so a test does not run it against one; a test runs the same
pull on a fake tracker and compares what it prints with this block. With one Story, pushed as
`AB#1`, whose title a teammate changed from "one" to "two":

```bash
fgraph tracker pull
# S-0001  AB#1  title  changed in the tracker by a teammate on 2026-12-11 10:00
# <<<<<<< record
# Raise the drinks the menu shows from none to one
# =======
# Raise the drinks the menu shows from none to two
# >>>>>>> tracker
# keep the record:   fgraph tracker pull S-0001 --keep
# take the tracker:  fgraph tracker pull S-0001 --take
#
# 1 item asked: S-0001
fgraph tracker pull S-0001 --keep
# S-0001	AB#1	put back	title
```

The answer names the id: `fgraph tracker pull S-0001 --keep` puts the record's title back on the
card, and `--take` would take the tracker's title into the record. A word with no id answers every
item the pull asks. Two of `--resolution`, `--keep` and `--take` together are refused, and so is
`--resolution ask`, since asking is what the pull does with no answer. The note in parentheses on a
`--take` line says that the take removes the item, as `(removes S-0001 from the record)`, or leaves
a field asked, as `(leaves the title asked)`. A start or a completion made in the tracker is a drift
of the same kind, and only the `--keep` line answers it. An answer for an id with no drift to answer
is refused, `fgraph: error: S-0001 has no drift to answer: fgraph tracker pull lists the items asked`,
with exit status 2 and nothing written.

## What you have now

- A remote that holds main, the record and the tags, and a second clone that reads them.
- A Story that landed and was answered, a version computed from it and tagged on the remote.
- An Upkeep that landed, and a patch named for it from the work alone.
- What was done per week, and what needs a host told apart from what ran.

## Read next

- [fgraph release](../reference.md#fgraph-release): the plan, the flags, the refusals, and what a
  tag can run after it.
- [fgraph land push](../reference.md#fgraph-land-push),
  [fgraph land tag](../reference.md#fgraph-land-tag) and
  [fgraph land pull-request](../reference.md#fgraph-land-pull-request): a landing that pushes, tags,
  or waits for a pull request.
- [fgraph flow](../reference.md#fgraph-flow) and [fgraph watch](../reference.md#fgraph-watch): the
  flow of the record, and the live frame.
- [fgraph record push](../reference.md#fgraph-record-push),
  [fgraph tracker plan](../reference.md#fgraph-tracker-plan) and
  [fgraph config](../reference.md#fgraph-config): the record carried by a pull request, the tracker,
  and every key.
- [Plan and deliver](plan-and-deliver.md): the work items, the branches and the landings that a
  release counts.
- [In sync with the code](in-sync-with-the-code.md): the words of the record and the modules that
  carry them.
- [Vocabulary and business model](vocabulary-and-business-model.md): the words of a project.
- [The features of fgraph](../../README.md#features): the other five pillars, each with a link.
