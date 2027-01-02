# Reference of fgraph

This page is the reference of fgraph: every command with its examples, each under a heading of its own, `fgraph NAME`; find one in the list Find a command below;
the model of the record is docs/domain-model.md, and the states, moves and attributes of a Feature, a work item and a Task are in [docs/lifecycle.md](lifecycle.md).

## Find a command

Each command of fgraph has a heading of its own, with its name in it, and a part of it a lower heading. The lists below link to each, in the pillars of fgraph and what belongs to none.

- [Plan and deliver](#plan-and-deliver)
  - [fgraph add](#fgraph-add) -- file a work item, a Feature, a Task or a term ([story](#fgraph-add-story), [upkeep](#fgraph-add-upkeep), [bug](#fgraph-add-bug), [spike](#fgraph-add-spike), [risk](#fgraph-add-risk), [feature](#fgraph-add-feature), [task](#fgraph-add-task), [term](#fgraph-add-term))
  - [fgraph amend](#fgraph-amend) -- rewrite a work item, a Feature, a Task or a term; a started one with --deviation ([feature](#fgraph-amend-feature), [task](#fgraph-amend-task), [term](#fgraph-amend-term))
  - [fgraph remove](#fgraph-remove) -- take a work item, a Task, a Feature or a term out of the record, with the reason
  - [fgraph reorder](#fgraph-reorder) -- order the Backlog: put one item right before another
  - [fgraph start](#fgraph-start) -- start a work item, a Feature or a Task
  - [fgraph block](#fgraph-block) -- block a started work item, Task or Feature, with the reason and who it waits on
  - [fgraph unblock](#fgraph-unblock) -- put a blocked work item, Task or Feature back to work
  - [fgraph complete](#fgraph-complete) -- complete a Task with its commit, or a work item
  - [fgraph land](#fgraph-land) -- land a work item on main, and set how it merges, the gate it passes, the push and the tag ([merge](#fgraph-land-merge), [gate](#fgraph-land-gate), [push](#fgraph-land-push), [pull-request](#fgraph-land-pull-request), [tag](#fgraph-land-tag))
  - [fgraph sync](#fgraph-sync) -- merge main into the branch of a work item when main moved
  - [fgraph commit](#fgraph-commit) -- commit the work of a Task in its worktree
  - [fgraph status](#fgraph-status) -- list the work by bucket: Backlog, InProgress, Completed and Removed
  - [fgraph watch](#fgraph-watch) -- follow the record live as the work moves
  - [fgraph flow](#fgraph-flow) -- print the work items completed per week and their cycle time
- [Knowledge and decisions](#knowledge-and-decisions)
  - [fgraph note](#fgraph-note) -- note a finding, a decision or a deviation on an item; replace a decision with --supersedes
  - [fgraph place](#fgraph-place) -- place a line of knowledge on the side of the project or the process
  - [fgraph verify](#fgraph-verify) -- record the answer to the criterion of a completed work item
  - [fgraph knowledge](#fgraph-knowledge) -- list the lines of knowledge of the record, by term or kind
  - [fgraph show](#fgraph-show) -- show one item, a line or a term whole
  - [fgraph about](#fgraph-about) -- list every link of an item, a Feature, a term or a file, or read a workflow over its terms
- [Vocabulary and business model](#vocabulary-and-business-model)
  - [fgraph terms](#fgraph-terms) -- list the terms of the vocabulary and their meanings
  - [fgraph relate](#fgraph-relate) -- relate two terms as is-a, part-of or a relation term
  - [fgraph graph](#fgraph-graph) -- export the whole record as one JSON document
- [In sync with the code](#in-sync-with-the-code)
  - [fgraph shortfall](#fgraph-shortfall) -- list where the record falls short of its vocabulary, or the gaps of a branch with --since
- [Working with AI agents](#working-with-ai-agents)
  - [fgraph brief](#fgraph-brief) -- print the whole brief of a work item for an agent
  - [fgraph hand](#fgraph-hand) -- hand a started work item over to another agent
  - [fgraph scope](#fgraph-scope) -- ask whether the brief of the started Task allows a write to a path
  - [fgraph goal](#fgraph-goal) -- print the /goal line that starts the work items of a Feature
  - [fgraph context](#fgraph-context) -- print the status, terms and standing lines a session starts from
  - [fgraph mcp](#fgraph-mcp) -- serve the record to an agent session as tools
- [Teams and releases](#teams-and-releases)
  - [fgraph delivery](#fgraph-delivery) -- print what each command of the record runs
  - [fgraph release](#fgraph-release) -- tag main with the next minor or patch version
  - [fgraph tracker](#fgraph-tracker) -- keep the items in step with a tracker: plan, push to it, drift and pull ([plan](#fgraph-tracker-plan), [push](#fgraph-tracker-push), [drift](#fgraph-tracker-drift), [pull](#fgraph-tracker-pull))
  - [fgraph record](#fgraph-record) -- carry the commits of the record to the remote of main ([push](#fgraph-record-push))
- [Setting up](#setting-up)
  - [fgraph init](#fgraph-init) -- make the record in a repository
  - [fgraph config](#fgraph-config) -- show the configuration of the record, set a key and undo a setting with unset ([show](#fgraph-config-show), [set](#fgraph-config-set), [unset](#fgraph-config-unset))
  - [fgraph seed](#fgraph-seed) -- build a throwaway record for a session that needs one
- [Every command](#every-command)
  - [The record a command reads](#the-record-a-command-reads)
  - [An id in any case](#an-id-in-any-case)
  - [Help and version](#help-and-version)
  - [A record fgraph refuses](#a-record-fgraph-refuses)
  - [What a write of the record commits](#what-a-write-of-the-record-commits)

## Plan and deliver

### fgraph add

`fgraph add` files a work item, a Feature, a Task or a term in the record. `fgraph add --help` lists the kinds it adds, and each kind prints its own:
`fgraph add story --help`.

An add of a Story, an Upkeep, a Bug, a Spike, a Risk or a Feature given no `--about` still
exits 0 and prints its `added ID` line alone on stdout. On stderr it writes one line,
`fgraph: warning: ID is about no term: tag it with fgraph amend ID --about TERM`, naming
the item and the amend that tags it (S-0215); `fgraph shortfall` lists every item about no term. `fgraph add task` is never warned about `--about`, as it takes
no `--about`. An add of a Task whose description names a bare file after the first of a group, as
`Changes tests/item/a.py, b.py`, writes one line on stderr per bare name, naming it and the path it
means: `fgraph: warning: T-0001: b.py names no file: write its path from the repository root, as
tests/item/b.py` (S-0300). An add of a Task whose title opens with `Handle`, `Update` or `Work on`
writes one line on stderr naming that verb and asking for the verb of the change in its place: `fgraph: warning: T-0001: the title opens with Update, which names no change: write the verb of the change in its place, as Add or Change` (S-0301). An add of a term of the process (`fgraph add term gate`, a name of the process)
is taken and writes one line on stderr, naming it and saying what it cannot be
(`fgraph: warning: gate is a term of the process: it cannot be removed or renamed, and it stays
on the side of the process`, B-0136). A term of the project is never warned. An add of
a guard Task of a Spike whose title, output or description holds a word that `fgraph complete`
reads as a path, with the development on, writes one line on stderr, exit 0, naming the words:
`fgraph: warning: T-0001 is a guard Task of a Spike whose brief reads as paths: wi/; fgraph complete asks its commit to change one of them: write the brief without them` (B-0183).

An item and a line of knowledge name the terms they are about, with `--about`
once per term. `fgraph note`, `fgraph add` of a work item or a Feature and
`fgraph amend` of one in Backlog, of a completed work item and of a completed Feature take it;
`fgraph amend S-0001 --about none` takes every term of the item away. A term the record holds none of exits 2, names `fgraph
add term` and writes nothing. On the branch of a work item the terms are those of
`main`, a term added there after the branch was cut included. `fgraph show` of
an item lists its terms and, after each line, the terms of the line; `fgraph show`
of a term lists, after its relations, the items about it and the lines about it,
each with the id of its item; `fgraph knowledge --about gate` lists the lines
about that term alone:

```sh
fgraph add story "Hold the landing" --given a --when b --then c --about gate
fgraph note S-0001 --decision "a gate runs on main" --about gate --about lane
fgraph amend S-0001 --about lane
fgraph show S-0001          # about  lane, and the line: decision  2026-11-22 UTC  a gate runs on main  (about gate, lane)
fgraph show gate            # gate, with the lines: items  S-0001, knowledge  S-0001  decision  2026-11-22 UTC  a gate runs on main
fgraph show S-0001#1        # that line whole: its day, kind, ref, text, mark, terms, files, superseded by
fgraph knowledge --about gate
# 2026-11-22 UTC  decision  S-0001#1  a gate runs on main  (about gate, lane)
```

A Story, an Upkeep, a Bug, a Spike and a Risk carry a complexity, `low`, `medium` or
`high`, none when it is left out: `fgraph add` takes `--complexity`, and `fgraph
amend` takes it in Backlog alone, in place of the one the item had. Every move
carries it. `fgraph show` lists it, after the terms, only when there is one, and
every work item of `fgraph status --format json` holds `complexity`, the word or
`null`; the text of `fgraph status` does not change. Any other word exits 2,
names the three and writes nothing. Which model a complexity maps to stays
outside fgraph, with whoever hands the item to an agent:

```sh
fgraph add story "Hold the landing" --given a --when b --then c --complexity high
fgraph amend S-0001 --complexity medium
fgraph show S-0001          # the line: complexity  medium
fgraph add story "Hold" --given a --when b --then c --complexity huge
# fgraph: error: --complexity 'huge' is none of low, medium, high
```

An item made by hand in the tracker takes its name at the add: `fgraph add story`,
`upkeep`, `bug`, `spike` and `feature` take `--external-name NAME` (the tools of
fgraph mcp the field `external_name`), at the add; `fgraph amend` replaces it or takes
it back (below); `fgraph add task` and
`fgraph add term` take none. A blank name exits 2 with `an external name is
never blank`, and a name another work item or Feature holds, in any bucket, exits 2
with `AB#7 is already the external name of S-0001`; nothing is added. Where the record
names a tracker, a name that is no counterpart of it exits 2 the same way, with `external
name "X" is no counterpart of azure-devops, which takes AB# and a number` (B-0277); with no
tracker named, any name that is not blank is kept. Nothing is added:

```sh
fgraph add story "Made by hand" --given a --when b --then c --external-name AB#7
fgraph show S-0001          # the line: external name AB#7
```

A work item can depend on another: `--depends-on ID` of `fgraph add` and of
`fgraph amend`, once per work item it waits for, of any kind. The start of it
is refused, with exit 2, while one it depends on is not completed, and the
refusal names each with its bucket; `fgraph show` lists them with their bucket
as they are now:

```sh
fgraph add story "Raise the Stories fgraph lists under Backlog from 1 to 2" \
  --given "a record with a Story in Backlog" \
  --when "a second Story is added" \
  --then "fgraph status lists both under Backlog" \
  --depends-on S-0001
# added S-0002

fgraph add task "Add a second Story to the listing" --parent S-0002 --output "changed: cli.py"
# added T-0002 to S-0002

fgraph start S-0002
# fgraph: error: S-0002 cannot start: it depends on S-0001, in backlog

fgraph show S-0002
# S-0002  Raise the Stories fgraph lists under Backlog from 1 to 2
#   bucket       backlog
#   depends on   S-0001 (backlog)
#   ...

fgraph status --backlog
# Backlog (2)
#   S-0001  [1 T]  Add the show command
# ~ S-0002  [1 T]  Raise the Stories fgraph lists under Backlog from 1 to 2
#   -- depends on S-0001
```

A work item can name the one it was found during: `--filed-during ID` of
`fgraph add`, of every kind of work item, once. The other work item has no
say in it, and `fgraph show` lists it from both sides, the second read from the
record:

```sh
fgraph add bug "Cut the traceback fgraph prints on a blank title from 1 to 0" \
  --observed "it prints a traceback" --expected "it exits 2 and names the title" \
  --steps "fgraph add story '' --given g --when w --then t" --seen-on "fgraph 0.37.0" \
  --filed-during S-0001
# added B-0001

fgraph show B-0001
# B-0001  Cut the traceback fgraph prints on a blank title from 1 to 0
#   bucket       backlog
#   filed during S-0001
#   ...

fgraph show S-0001
# S-0001  ...
#   bucket       in-progress
#   filed here   B-0001
#   ...
```

An id that is no work item of the record and a removed work item are refused
with exit 2, and nothing is written. `fgraph amend` does not take it: when a
work item was found does not change. A Risk in Backlog or completed is a work item here too
(S-0321): `--filed-during R-0001` of `fgraph add story`, `bug`, `upkeep`, `spike` or `risk`
is taken, `fgraph show` of the new item prints `filed during R-0001`, and `fgraph show R-0001`
lists the item under `filed here`; a Risk removed, or an id the record lacks, is refused as
any work item is. The Risk it names is the one `fgraph complete R-0001 --answer occurred` reads.

A work item can name the completed one whose landed behavior it changes:
`--amends ID` of `fgraph add`, of every kind of work item, once. The other work
item has no say in it, and `fgraph show` lists it from both sides, the second
read from the record:

```sh
fgraph add story "Raise the kinds of work item fgraph adds from 4 to 5" \
  --given "a record" --when "fgraph add is run" --then "it adds the new kind" \
  --amends S-0001
# added S-0002

fgraph show S-0002
# S-0002  Raise the kinds of work item fgraph adds from 4 to 5
#   bucket       backlog
#   amends       S-0001
#   ...

fgraph show S-0001
# S-0001  ...
#   bucket       completed
#   amended by   S-0002
#   ...
```

An id that is no work item of the record and a work item that is not completed
are refused with exit 2, and nothing is written. `fgraph amend` does not take
it: which work item the new one changes does not change.

The prefix `S` of a Story is one letter, as that of every other kind, since
the developer's choice of 2026-11-21: `Q` for the Spike left `S` to the
Story, which until then was written `ST-0001`. The Stories of flowgraph
itself were renamed with their numbers kept, `ST-0036` to `S-0036`; the
commits made before keep `ST` in their messages and map to the new ids by
the number. `fgraph` reads `S` alone: an `items/ST-0001.toml` of an older
record is left alone as a file of a prefix no kind knows, neither read as a
Story nor renamed.

A work item the record does not hold is refused with the hand-back named: the
finding goes in the hand-back of the lane and the coordinator files it on main
with `fgraph add --filed-during`.

```sh
fgraph add bug "A defect found" --filed-during S-0001 ...
# fgraph: error: B-0001 is not written here: the branch wi/S-0001-raise-the-stories-fgraph writes S-0001 alone; put the finding in your hand-back and the coordinator files it on main with fgraph add --filed-during S-0001
```

#### fgraph add story

`fgraph add story` files a Story, the work whose end is a behavior the user runs and did not have, with its Given, When and Then. Add a Story with its
title and its one Given / When / Then, then list the record by bucket. The
title names the outcome: a directional verb, the target metric or behavior,
and the quantified shift or target state (`docs/domain-model.md`, Titles):

```sh
fgraph add story "Raise the Stories fgraph lists under Backlog from 0 to 1" \
  --given "a record with no items" \
  --when "a Story is added" \
  --then "fgraph status lists it under Backlog"
# added S-0001

fgraph status
# Backlog (1)
#   S-0001  []  Raise the Stories fgraph lists under Backlog from 0 to 1
# In Progress (0/3)
# Completed (0)
```

A Story may state its Then as invariants instead, each an `--invariant` that
holds after the When, given once per invariant, two or more (S-0251, S-0278).
Exactly one of `--then` and `--invariant` is given:

```sh
fgraph add story "Raise the forms of a Then from one to two" \
  --given "a record with no items" \
  --when "a Story is added with its invariants" \
  --invariant "fgraph show prints each invariant on a line of its own" \
  --invariant "the JSON holds the invariants as a list"
# added S-0002

fgraph add story "a title" --given G --when W --then T --invariant I
# fgraph add story: error: argument --invariant: not allowed with argument --then

fgraph add story "a title" --given G --when W
# fgraph add story: error: one of the arguments --then --invariant --case is required

fgraph add story "a title" --given G --when W --invariant I
# fgraph: error: a Then stated in invariants takes 2 invariants or more, not 1

fgraph add story "a title" --given G --when W --invariant I --invariant " "
# fgraph: error: invariant 2 is empty

fgraph add story "a title" --given G --when W --rule R
# fgraph add story: error: --rule is renamed --invariant
```

Each exits 2 and adds nothing. `--rule`, the name of the option before S-0278,
is refused as renamed to `--invariant` on `add story`, `add upkeep` and
`amend`, and is not kept as an alias; a work item file that holds the key
`rules` in its criterion is still read, and written back with the key
`invariants`. An Upkeep takes the forms of a Story: one of `--then`,
`--invariant` or `--case`, given as for a Story.

A Story may state its Then as cases too, each a `--case 'INPUT=>OUTPUT'` with
the input and its output, split at the first `=>`, given once per case, two or
more (S-0252). Exactly one of `--then`, `--invariant` and `--case` is given, the
usage reads `(--then STATE | --invariant INVARIANT | --case INPUT=>OUTPUT)`, and an input
or an output holds one line:

```sh
fgraph add story "Raise the forms of a Then from two to three" \
  --given "a record with no items" \
  --when "a Story is added with its cases" \
  --case "fgraph show S-0003=>each case on a line of its own" \
  --case "fgraph show S-0003 --format json=>the cases as a list"
# added S-0003

fgraph add story "a title" --given G --when W --case "no arrow"
# fgraph add story: error: argument --case: 'no arrow' is not INPUT=>OUTPUT

fgraph add story "a title" --given G --when W --case "a=>b"
# fgraph: error: a Then stated in cases takes 2 cases or more, not 1

fgraph add story "a title" --given G --when W --case "a=>b" --case "c=> "
# fgraph: error: case 2 output is empty

fgraph add story "a title" --given G --when W --invariant I --case "a=>b"
# fgraph add story: error: argument --case: not allowed with argument --invariant
```

Each exits 2 and adds nothing. `fgraph show` and `fgraph brief` print each case
as `case N`, its input, `=>` and its output; with `--format json` the
`criterion` holds `cases` as a list of `input` and `output`, `null` for every
other form:

```sh
fgraph show S-0003
# S-0003  Raise the forms of a Then from two to three
#   bucket       backlog
#   given        a record with no items
#   when         a Story is added with its cases
#   case 1       fgraph show S-0003 => each case on a line of its own
#   case 2       fgraph show S-0003 --format json => the cases as a list
# Tasks (0)
```

`fgraph show` and `fgraph brief` print the Given, the When and each invariant
on a line of its own, an invariant of several lines under the column of its
first value; with `--format json` the `criterion` holds `invariants` as a list
of texts, `null` for every other form:

```sh
fgraph show S-0002
# S-0002  Raise the forms of a Then from one to two
#   bucket       backlog
#   given        a record with no items
#   when         a Story is added with its invariants
#   invariant 1  fgraph show prints each invariant on a line of its own
#   invariant 2  the JSON holds the invariants as a list
# Tasks (0)
```

#### fgraph add upkeep

`fgraph add upkeep` files an Upkeep, the work that keeps a behavior and changes its inside, with its Given, When and Then. An Upkeep is work that keeps a behavior and changes the inside, such as a
split of a module. Its criterion is a Given / When whose When already runs,
and its Then, one state or as invariants or as cases, says it still holds. Its id
counts on its own, `U-0001`:

```sh
fgraph add upkeep "Cut the lines of the largest module of src/flowgraph from 1068 to 400" \
  --given "main" \
  --when "make check runs" \
  --then "it still passes"
# added U-0001

fgraph status
# Backlog (1)
#   U-0001  []  Cut the lines of the largest module of src/flowgraph from 1068 to 400
# In Progress (0/3)
# Completed (0)
```

`fgraph show U-0001` shows it with its criterion and its Tasks. An Upkeep
takes Tasks and moves as a Story does, by the same commands; a Task id counts
across both kinds:

```sh
fgraph add task "Split src/flowgraph/story.py into the story package" \
  --parent U-0001 \
  --output "created: src/flowgraph/story/ with no module above 400 lines"
# added T-0001 to U-0001

fgraph start U-0001
# started U-0001
# branch wi/U-0001-cut-the-lines-of in /src/project.worktrees/U-0001-cut-the-lines-of
fgraph start T-0001
# started T-0001 of U-0001
fgraph complete T-0001 --commit 0636c92
# completed T-0001 of U-0001 at 0636c92
fgraph complete U-0001 --commit 6db7fac
# completed U-0001 at 6db7fac
```

An Upkeep is kept as `items/U-0001.toml`, its Tasks inside it.

#### fgraph add bug

`fgraph add bug` files a Bug, a behavior that fails, with what was observed, what was expected and how it is reproduced. A Bug is a behavior that fails. Its criterion is what is observed and what is
expected instead, the commands that reproduce it from an empty repository and what it was seen on, and its id
counts on its own, `B-0001`. `--steps` is free text, never blank. `--seen-on` takes a version
(0.58.0, v0.58.0 or fgraph 0.58.0) or a commit sha of 7 to 40 hex digits; any other text is
refused at an add and an amend, exit 2, and nothing is changed. An add without either exits 2
naming it; fgraph gives seen on no default:

```sh
fgraph add bug "Cut the tracebacks fgraph --dir prints for a file from 1 to 0" \
  --observed "fgraph --dir given a file prints a traceback" \
  --expected "it exits 2 and names the path" \
  --steps "fgraph --dir README.md status" --seen-on "fgraph 0.37.0"
# added B-0001

fgraph show B-0001
# B-0001  Cut the tracebacks fgraph --dir prints for a file from 1 to 0
#   bucket       backlog
#   observed     fgraph --dir given a file prints a traceback
#   expected     it exits 2 and names the path
#   steps        fgraph --dir README.md status
#   seen on      fgraph 0.37.0
# Tasks (0)
```

A Bug takes Tasks and moves as a Story does, by the same commands, and joins
the queue of the Backlog. `fgraph amend B-0001 --expected "..."` rewrites its
criterion, and `--steps` and `--seen-on` rewrite its steps and what it was seen on,
either alone; `--given` on a Bug, or `--observed`, `--expected`, `--steps` or
`--seen-on` on a Story, exits 2. A Bug filed before the two options was kept
without them: it shows neither line, and `fgraph amend` gives it both together,
`--steps` and `--seen-on`, one alone exiting 2 (`B-0001 was filed without steps and
seen on: amend --steps and --seen-on together`). A Bug filed with a test, `--test`,
takes `--test` at amend, which rewrites it and nothing else of the form: `--steps` on it
exits 2 (`B-0001 has no steps: ...`), and `--test` on a Bug of steps exits 2 (`B-0002 has no
test: ...`), so amend never moves a Bug between the two. The Bug that a no at `fgraph verify`
files holds its steps and seen on when the item it answers holds a commit: the When of
a Story or an Upkeep, or the steps of a Bug, and that commit. An item completed with no
commit, or a Bug with no steps, files a Bug with neither. A Bug is kept as `items/B-0001.toml`, its criterion
table of `observed` and `expected`, and `steps` and `seen_on` where it was filed with
them; `fgraph show --format json` and `fgraph brief --format json` hold `steps`, `test` and
`seen_on` in the criterion, `null` for a part the Bug does not state.

A Bug says how it is reproduced in one of two forms, `--steps TEXT | --test ID`, exactly
one given: its steps, or the id of a test that fails, `PATH::NAME` on one line, which fgraph
stores and prints and never runs. `--seen-on` is given with either. An add with both exits 2
(`argument --test: not allowed with argument --steps`), an add with neither exits 2 (`one of
the arguments --steps --test is required`), and an id that is not `PATH::NAME` on one line
exits 2 with `a test is PATH::NAME on one line, not 'ID'`. `fgraph show` prints `test` where
another Bug prints `steps`. A no at `fgraph verify` of a Bug filed with a test, completed with
a commit, files a Bug with the same test seen on that commit, and with no commit a Bug with
neither.

#### fgraph add spike

`fgraph add spike` files a Spike, a question to answer, with a hypothesis answered yes or no, or with options compared on measures. A Spike is a question to answer. Its criterion is a hypothesis, a yes/no
question, and it is completed with the decision that answers it and the yes
or no of the hypothesis. Its id counts on its own, `Q-0001`, Q for question:

```sh
fgraph add spike "Settle whether one file per item can hold the record" \
  --hypothesis "Can one file per item hold the record?" \
  --description "falsified by: a read of the record takes over a second
budget: one run of the timing"
# added Q-0001

fgraph complete Q-0001 --commit 677f9b0 \
  --decision "one file per work item, its Tasks inside" --answer yes
# completed Q-0001 at 677f9b0

fgraph show Q-0001
# Q-0001  Settle whether one file per item can hold the record
#   bucket       completed
#   commit       677f9b0
#   description  falsified by: a read of the record takes over a second
#                budget: one run of the timing
#   hypothesis   Can one file per item hold the record?
#   answer       yes
# ...
```

The decision of the Spike is printed once, as its knowledge line under Knowledge with its ref,
`Q-0001#1`, after the Tasks; the criterion prints its answer alone. A decision no line holds,
as a Spike completed before its line was kept, is printed under the criterion as before.

The description of a Spike holds a line `falsified by:`, what would show the hypothesis
wrong, and a line `budget:`, the time or the runs the test takes, each on its own line
with some text after its colon. The word is read at the start of a line after optional
spaces, case aside. An add of a Spike, in either form, whose description lacks either line
or has none exits 2, names each missing line with how to write it, and adds nothing; the
tool add_spike is refused the same way.

A Spike takes Tasks and moves as a Story does, and `fgraph land` takes
`--decision` and `--answer` as `fgraph complete` does. `--answer` is `yes` or
`no`, and a no completes the Spike as a yes does: nothing is refused for it and
no Bug is filed. A Spike completed without its decision or without its answer
exits 2, and so does a decision or an answer given for any other kind or for a
Task. A Spike completed before the answer was taken holds none and is shown as
before. `fgraph knowledge --kind decision` lists the decision with its answer.
`fgraph complete` and `fgraph land` also take `--about TERM`, once per term, and
`--governs PATH`, once per file: the decision of the Spike is kept as a standing knowledge
line of its own, `Q-0001#N`, with the text of the decision and its answer, about those terms
and governing those files, as `fgraph note --decision` reads them, so `fgraph knowledge
--about TERM` lists it and `fgraph show Q-0001#N` prints it. A Spike given neither keeps the
line about no term and governing no file; a term the record does not hold exits 2, and so
does `--about` or `--governs` given with no `--decision` or for any other kind or a Task,
with nothing written. A Spike completed before this keeps no ref.
With the development off a Spike is completed with its decision and no
commit, as any other kind is. `fgraph amend Q-0001 --hypothesis "..."` rewrites the hypothesis while
the Spike is in Backlog. A Spike is kept as `items/Q-0001.toml`.

A Spike states its question in one of two forms, `--hypothesis TEXT | --option TEXT`, exactly
one given: a yes/no question, or the options it compares, `--option` once per option, 2 or
more, each on one line and given once, on the measures they are compared on, `--measure`
once per measure, 1 or more, each on one line:

```sh
fgraph add spike "Choose the store of the record" \
  --option "one file per item" --option "one database" --measure "the size of a diff" \
  --description "falsified by: one database reads the record faster than one file
budget: one timed read of each"
# added Q-0002

fgraph show Q-0002
# Q-0002  Choose the store of the record
#   bucket       backlog
#   description  falsified by: one database reads the record faster than one file
#                budget: one timed read of each
#   option 1     one file per item
#   option 2     one database
#   measure 1    the size of a diff
# Tasks (0)
```

Each refusal exits 2 and adds nothing: one option (`a comparison takes 2 options or more,
not 1`), no measure (`a comparison takes 1 measure or more, not 0`), an option given twice
(`option 2 repeats option 1: 'A'`), `--option` beside `--hypothesis` (`argument --option: not
allowed with argument --hypothesis`), `--measure` beside `--hypothesis` (`--measure goes with
--option, not --hypothesis`), a blank one (`option 2 is empty`) and one of several lines
(`option 1 takes one line`). `fgraph show` and `fgraph brief` print one `option N` line per
option and one `measure N` line per measure, and no hypothesis line; a completed one prints its
`decision` and `answer` first. With `--format json` the criterion holds `options` and
`measures` as lists, null for every other form. A Spike of options is completed with
`--decision` and `--answer`, the answer one of its options. A word that is none of them, or no
answer, exits 2 and leaves the Spike in progress, before the merge of a landing, with the
refusal line that names the options in quotes:

```text
fgraph: error: Q-0002 is completed with one of its options as its answer: "one file per item", "one database"
```

A landing with one of the options completes it with that answer, and `fgraph knowledge`
lists its decision with the answer:

```sh
fgraph land Q-0002 --message "feat: land Q-0002" \
  --decision "one file per item holds the record" --answer "one file per item"
# landed Q-0002 at 4e1c9a2
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
```

The prefix `Q` is the developer's choice of 2026-11-21; until then a Spike
was written `SP-0001`. `fgraph` reads `Q` alone: an `items/SP-0001.toml` of
an older record is left alone as a file of a prefix no kind knows, neither
read as a Spike nor renamed.

#### fgraph add risk

`fgraph add risk` files a Risk, an event that may happen, with its trigger and its impact. A Risk is an event that may happen. Its title names the event, and its criterion is what is
observed when it happens, what it costs then and, where one is given, what is planned for it
while it is open. Its id counts on its own, `R-0001`:

```sh
fgraph add risk "The push of main is refused by the host" \
  --trigger "fgraph land exits non-zero after the merge" \
  --impact "main and its remote disagree until a push by hand" \
  --response "read the exit status of every landing"
# added R-0001

fgraph show R-0001
# R-0001  The push of main is refused by the host
#   bucket       backlog
#   trigger      fgraph land exits non-zero after the merge
#   impact       main and its remote disagree until a push by hand
#   response     read the exit status of every landing
# Tasks (0)
```

`--trigger` and `--impact` are required: a missing one exits 2, named, and nothing is added. It
takes `--parent`, `--about`, `--filed-during`, `--complexity` and `--description` as a Story
does, and no `--realizes`, `--amends` or `--external-name`. `--depends-on` names a Story, an
Upkeep, a Bug or a Spike it waits for, which `fgraph show` prints with its bucket, as `depends on
S-0001 (backlog)`; a Risk, a Feature or an id the record lacks exits 2 and adds nothing. `fgraph show
--format json` holds `trigger`, `impact` and `response` in its `criterion`, `null` for a part not
stated, and `kind` is `risk`.

`fgraph brief`, `about`, `graph`, `shortfall`, `knowledge` and `watch` read a Risk as they read any
work item (S-0325): no command prints `[WARN] not implemented yet` of one. The three options that
relate an item to another take no Risk for good, since a Risk is no work another item waits for,
changes or is replaced by: `--depends-on`, `--amends` and `--superseded-by`, of an add, an amend or a
remove, write nothing and exit 2 with the line of any id the option takes none of, `fgraph: error:
'R-0001' is no Story, Upkeep, Bug or Spike id`. So a Risk depends on a Story, an Upkeep, a Bug or a
Spike and on no Risk; `--filed-during` takes it (S-0321).
- `goal`, `reorder` and `commit` take no Risk: they refuse its id with exit 2, as any text that is
  no id they take. A `start` with no id never starts one. `verify` refuses a completed Risk as a
  Spike: `fgraph: error: R-0001 is a Risk: fgraph verify takes a completed Story, Bug or Upkeep`.

A Risk takes Tasks (S-0320): `fgraph add task --parent R-0001 --output TEXT --check COMMAND` adds
one as to a Story, and `fgraph start R-0001` starts the Risk by its id alone, as it starts a Story:
it makes the branch `wi/R-0001-slug` and its worktree, and exits 2 with `R-0001 has no Task to
start with` while it holds none, and with `R-0001 has no complexity to start with` under
`development.driver = agent` while it has none. A Risk waits for what it depends on as a Story
does, and a Risk under a Feature starts whatever the state of the Feature, since it is no work item
of it. A `start` with no id, and a landing or a completion of another item, never start a Risk.
The Tasks of a Risk are started, committed, blocked and completed in its worktree as those of a
Story; `fgraph block`, `unblock`, `hand` and `note --progress` take the Risk. `fgraph status`
lists a Risk started in In Progress as any started item, `R-0001  0/1 T  title`, in the text, the
board and the JSON, under `limits.started` and `development.parallel` as any started item.
`fgraph land R-0001 --answer mitigated --decision TEXT --message TEXT` merges its branch as it
does a Story's, under each `development.merge`, completes the Risk with the answer mitigated, its
Tasks being what mitigates it, so no item it depends on is read, keeps the decision as a plain
line, and prints `landed R-0001 at SHA` and no `run:` line. A Risk that holds Tasks lands with the
answer mitigated alone, and one of its Tasks at least is completed: a landing with no answer, with
another than mitigated, with a Task not completed, or with every Task removed exits 2 with main
and the branch where they were, `R-0001 lands with the answer mitigated alone, not the answer
resolved` or `R-0001 has no completed Task: the answer mitigated needs one`; `fgraph complete
R-0001 --answer mitigated` of a started Risk whose Tasks are all removed is refused the same way.
`fgraph verify` refuses the landed Risk as a completed Spike, `fgraph release` counts it as a patch
and asks no answer of it, and `fgraph show` prints its Done block with `verified none`.

A Risk stands under a Feature with `--parent` and is no work item of it (S-0322). `fgraph show
F-0001` lists the Risks under it that are neither completed nor removed, those in Backlog, started
and blocked, in a block of their own after its work items, in the order they were filed, each line
`id  title  bucket` as a line of its work items (a blocked Risk in `in-progress`, as a blocked work
item); with none the block is not printed and the output is what it was. `show` of the Feature
warns of none of them. A Risk completed or removed is on no line of the block: `fgraph status`
lists it in its place, as under fgraph status, and `fgraph show R-0001` tells its bucket and its parent. The JSON
holds them under `risks`, each with `bucket`, `id` and `title` as the items of `work_items`, and an
empty list for none. The block `Risks` of `fgraph status` is as it was: Backlog alone, no bucket.

```sh
fgraph show F-0001
# F-0001  Raise the kinds of work a project tracks with fgraph from 1 to 5
#   bucket       in-progress
# Criteria (1), met 1 of 1
#   1  met      a developer adds every kind of work  S-0001
# Work items (1)
#   S-0001  Raise the Stories fgraph lists under Backlog from 0 to 1  completed
# Risks (1)
#   R-0001  The push of main is refused by the host  in-progress
```

A Risk counts in no number of the Feature: not `0/2 W` of `fgraph status`, not its Done count, not
the criteria met. The Feature is completed with its last work item while a Risk under it is open,
started or blocked, and the Risk stays as it was, under the Feature; the remove of its last work
item leaves it started, as with no Risk, and a Risk added with `--realizes` or amended with it is
refused with exit 2, `fgraph add risk` as an argument it does not know. A Risk is no work item of
a Feature: `fgraph about` and `fgraph goal` of the Feature still warn of its Risks (S-0325).

#### fgraph add feature

`fgraph add feature` files a Feature, a bigger outcome that groups work items, with its criteria. A Feature groups work items toward one bigger outcome. It states one or more
criteria, what the user experiences, and holds no Task. A work item is added
under it with `--parent`; without one it stands alone:

```sh
fgraph add feature "Raise the kinds of work a project tracks with fgraph from 1 to 5" \
  --criterion "a developer sees every work item of the project by bucket" \
  --criterion "a developer adds every kind of work"
# added F-0001

fgraph add story "Raise the Stories fgraph lists under Backlog from 0 to 1" \
  --given "a record with no items" --when "a Story is added" \
  --then "fgraph status lists it under Backlog" --parent F-0001
# added S-0001

fgraph show F-0001
# F-0001  Raise the kinds of work a project tracks with fgraph from 1 to 5
#   bucket       backlog
# Criteria (2)
#   a developer sees every work item of the project by bucket
#   a developer adds every kind of work
# Work items (1)
#   S-0001  Raise the Stories fgraph lists under Backlog from 0 to 1  backlog
```

A Feature has a state of its own, kept in its file as that of a work item is:
it is in Backlog until `fgraph start` starts it, InProgress from then on,
with its started time, and Completed once its last work item is completed,
with its completed time and the commit of that completion (below). `fgraph
show S-0001` names the Feature as its `parent`. An add exits 2 and names why
when a criterion or the title is blank or when `--parent` names no Feature of
the record, or one completed or removed. A work item added alone is put
under a Feature later, by the same rule, and one under a Feature taken out
while that one is in Backlog, with `fgraph amend --parent` (below). The
wording of a Feature in Backlog is rewritten with
`fgraph amend` too, and a Feature in Backlog, or a started or blocked Feature
once no work item of it is started, is removed with `fgraph remove`, its work
items in Backlog with it (below). A Feature is kept as `items/F-0001.toml`.

A work item under a Feature may name the one criterion of it that its own
criterion is, by its place in the list counted from 1. The link is optional
(the decision kept on F-0013: a Feature may hold work items whose criterion is
none of its criteria), and two work items may name one criterion. `fgraph add`
takes `--realizes N` beside `--parent`, and `fgraph amend` takes it for a work
item in Backlog and, with `--deviation`, for a started or blocked one, `none`
taking it away:

```sh
fgraph add story "Raise the kinds of work item fgraph adds from 1 to 2" \
  --given "a record with a Story" --when "an Upkeep is added" \
  --then "fgraph status lists both kinds under Backlog" --parent F-0001 --realizes 2
# added S-0002

fgraph show S-0002
# S-0002  Raise the kinds of work item fgraph adds from 1 to 2
#   bucket       backlog
#   parent       F-0001
#   realizes     2  a developer adds every kind of work
#   given        a record with a Story
#   when         an Upkeep is added
#   then         fgraph status lists both kinds under Backlog
# Tasks (0)

fgraph amend S-0002 --realizes 1
# amended S-0002

fgraph amend S-0002 --realizes none
# amended S-0002

fgraph add story "Hold" --given a --when b --then c --parent F-0001 --realizes 3
# fgraph: error: F-0001 has no criterion 3: its criteria count from 1 to 2
```

An add or an amend exits 2 and writes nothing for a work item that stands
alone, for a number the Feature does not have, for `0`, for a word that is
neither a number nor `none`, and for a Feature id: a Feature is amended by its
title, its description, its criteria, its terms and its external name. A completed Feature takes
`--about` and `--external-name` alone, as a completed work item does, with no `--deviation`. A work item started already
is amended with its deviation. `fgraph amend F-0001 --criterion` rewrites the list and leaves
the number a work item names as written, and `fgraph show` says `none of the
criteria of F-0001` for a number past the end. An amend that would put another text at the place a completed work
item realizes is refused, exit 2, with nothing written, one line naming the work
item, its place and its text:

```sh
fgraph amend F-0001 --criterion "A buyer sees a price" --criterion "A buyer sees a receipt"
# fgraph: error: F-0001 cannot change its criteria: S-0001 is completed for criterion 2, A buyer pays -- keep that text at place 2
```

An amend that would take away a criterion a work item in Backlog or started
realizes, by leaving its number past the end, is refused the same way, exit 2,
with nothing written, one line naming the work item, its state, its place and
its text. A criterion reworded at its place is let through, and so is one a
removed work item realizes.

```sh
fgraph amend F-0001 --criterion "A buyer sees a price"
# fgraph: error: F-0001 cannot change its criteria: S-0002 is in backlog for criterion 2, A buyer pays -- point it at another criterion first
```

It is refused the same way when the text a work item in Backlog or started
realizes stays in the list at another place, as when the first criterion is
dropped: no work item follows its criterion on its own. The line names the work
item, its state, its place, its text and the place the text moves to, and the
way out: point the work item at none first, then at that place, a started one
with its deviation, then, after fgraph sync in its worktree, at that place.

```sh
fgraph amend F-0001 --criterion "A buyer pays by card" --criterion "A buyer gets a receipt"
# fgraph: error: F-0001 cannot change its criteria: S-0001 is in backlog for criterion 2, A buyer pays by card -- that text moves to place 1; point it at none first, then at that place
```

A started work item reads `is started for criterion 2, A buyer pays by card --
that text moves to place 1; point it at none first with its deviation, then,
after fgraph sync in its worktree, at that place`. That text is asked before a
place past the end: a work item on the last criterion, whose place falls off
the end while its text stays in the list, is told the place the text moves to
too, and only one whose text is gone gets the line above, `point it at another
criterion first`.

A criterion taken away whose place is not past the end is refused too: a
work item in Backlog or started whose text is gone from the list, while the
text now at its place stood at another place of the old list, would read that
other text with no word, so the amend is refused the same way, exit 2, with nothing
written. The line names the work item, its state, its place and its text, and
the way out: point the work item at none first, then at another criterion once
the Feature is amended, a started one with its deviation, then, after fgraph
sync in its worktree. A criterion reworded at its place, the new text standing
at no place of the old list, is let through as before; so is one amend that
drops the criterion and rewords the one at the place of a work item, which the
text alone does not tell from a rewording.

```sh
fgraph amend F-0001 --criterion "A buyer pays"
# fgraph: error: F-0001 cannot change its criteria: S-0001 is in backlog for criterion 1, A buyer sees a price -- that text is taken away and another takes its place; point it at none first, then at another criterion
```

A started work item reads `is started for criterion 1, A buyer sees a price --
that text is taken away and another takes its place; point it at none first with
its deviation, then, after fgraph sync in its worktree, at another criterion`.
So the cases refused for a work item in Backlog or started are three: its text
moves to another place, its text is gone with its place past the end, and its
text is gone with another old text at its place.

A started or blocked work item is pointed at a place from its worktree only
while the criteria of its Feature there are those main holds, as
`fgraph sync` leaves them. When main amended the Feature since, the amend is
refused, exit 2, with nothing written, and the line names the sync; `--realizes
none` is let by with no sync, and so is an amend run on main.

```sh
fgraph amend S-0001 --realizes 2 --deviation "pointed"
# fgraph: error: S-0001 is started: the criteria of F-0001 in its worktree are behind main -- run fgraph sync in its worktree first
```

A Feature file without a state line reads as a Feature in Backlog: every
Feature written before it had a state is such a file. `fgraph status` and
`fgraph show` list that Feature in the bucket its work items derive, as they
did -- InProgress once one of them is started or completed, Completed when
each is completed or removed -- a started work item of it is worked and
completed as before, and `fgraph start` of the Feature starts its next work
item in Backlog and writes the state line. A Feature never started is
completed by nothing: the completion of its last work item writes that work
item alone, and the Feature keeps its derived bucket, listed under Completed
without a commit, `F-0001  7/7 W  <title>`.

The state of a Feature reverses the developer's decision of 2026-11-21 that a
Feature has no state and that its bucket is derived from its work items. The
developer's words of the same day reversed it: starting a Feature starts its
work items one by one, in separate branches when git is used for the
development; they are completed but all stay in progress, and the Feature
moves to Completed when all are. The developer's word of 2026-11-23 replaced
the one-by-one start: the work items of a started Feature start side by side,
limited by `[limits] started` and `[development] parallel`.

This reverses the developer's decision of 2026-11-21 that listed the Features
in a block of their own above the buckets, under a heading `Features`, each
with its derived bucket before its title, while a work item under a Feature
stayed in its own bucket. By the developer's words of the same day a Feature
is part of the Backlog and just holds its work items, so no heading
`Features` is listed any more.

#### fgraph add task

`fgraph add task` files a Task under a work item, with its title, its expected output and its check. Write the Tasks of a Story, then show it with them. A Task title is
an action verb and its work object, with no arrow or target state; `--output`
says what is there once the Task is completed, the result written once:

```sh
fgraph add task "Add the show command to src/flowgraph/cli.py, listing a Story" \
  --parent S-0001 \
  --output "changed: src/flowgraph/cli.py gains the show command"
# added T-0001 to S-0001

fgraph show S-0001
# S-0001  Raise the Stories fgraph lists under Backlog from 0 to 1
#   bucket       backlog
#   given        a record with no items
#   when         a Story is added
#   then         fgraph status lists it under Backlog
# Tasks (1)
#   T-0001  Add the show command to src/flowgraph/cli.py, listing a Story
#     expected output  changed: src/flowgraph/cli.py gains the show command
```

`--description "<text>"` adds free text to a Story or a Task. A blank title or
part exits 2 and is named; so does a parent, or a Story to show, that the
record does not hold. Each Story is one file, `items/S-0001.toml`, in the
record, with its Tasks inside it; a Task id, `T-0001`, counts across the
record. In a git repository it counts across the worktrees too: the next Task
id is one above the highest in the record of main and of every worktree, so a
Task added on a branch never takes an id main hands out meanwhile.

With the development on (`development.enabled`), a Task is added with the
command that checks it, `--check COMMAND`, which `fgraph show` lists under the
Task; without it the add exits 2 naming `--check`, and a blank command is
refused. A Spike holds one Task: added to a Spike with no `--check`, it is a
guard whose check fgraph builds, `fgraph show Q-0001 --format json | jq -e
'.progress[] | select(.text | startswith("Proposed answer: "))'`, which needs
`jq` on the machine that completes it; the Task of a Spike takes no `--check`, so a
`--check` given to it exits 2 with `fgraph: error: the Task of a Spike takes no --check:
fgraph writes its check, which reads its proposed answer`, with the development on or off,
and no Task is written, and so is `fgraph amend T-0001 --check` on it, which keeps its check;
a second Task of a Spike, a removed one not counted, exits 2 with `fgraph: error: Q-0001 holds its one Task, T-0001: a Spike holds one Task`.
A check in the form of board 1, a command then `->` and an expected
result, is refused at `fgraph add task --check` and at `fgraph amend --check`
with `fgraph: error: a check takes no -> with an expected result: it is one
shell command judged by its exit status -- the shell reads a bare -> as a redirection into a file`,
since the shell would redirect the output into a file and judge the command
before the arrow alone; an arrow inside quotes, as
`grep -q 'a -> b' README.md`, is taken; and a check a record already holds in
that form is left as it is, read and run as before. With the development off, `--check` exits 2 naming
`development.enabled`. `--guard` with `--check` adds a Task whose check is meant
to pass on its first run, so `fgraph complete` asks no red of it, and `fgraph
show` lists `guard yes` under it: `fgraph add task "Keep make check green"
--parent S-0001 --output "..." --check "make check" --guard`; `--guard` with no
check is refused. `fgraph amend T-0001 --guard` makes the check of a Task in Backlog a guard, and that of a started Task with `--deviation` (B-0280), and left out the kind of its check is kept. An add of a Task with no `--guard` whose title, output and description
name only files under `development.test_paths` (`tests/` by default) warns on stderr and names `fgraph amend T-0001 --guard`: the red proof takes those files from the commit given, so the check cannot
show red at `fgraph complete`. A Task added before holds no check and is read, started
and completed as it was. `fgraph complete` of a Task that holds a check runs it,
in the worktree of its work item, and writes what it prints as it prints it. A
check that exits with another status than 0 refuses the complete with exit 2,
naming the Task, the command and the status; nothing is written and the Task
stays started. A check that passes completes the Task as before. The complete
then runs the check once more, at the parent of the first commit on the branch
whose subject cites the Task, as `fgraph commit` writes it (`feat: ...
(S-0001, T-0001)`), in a worktree of its own that it removes after. Where no commit cites the Task, before is the parent of the commit given to `fgraph complete` That
run is silent: neither a line of fgraph nor any output of the check
reaches stdout or stderr, whatever its exit status, so a complete that succeeds
shows only the run on the worktree. The files under `development.test_paths` (`tests/` by default) are those of the
commit given, not of the parent, so a Task whose one commit edits a test and the
source it tests is red there. Where the check exits 0 there, the check could not fail, so the complete is refused
with exit 2 and nothing is written, the line saying its check
exits 0 before its first work commit and naming the way out: `fgraph amend
T-nnnn --guard --deviation TEXT`, which makes the started Task a guard (B-0280). A Task added with `--guard`
asks no such proof, and neither does a Task with no check, a complete with no
commit or work that no commit subject cites. Last, where `development.lint` is set, the complete runs it
through the shell in the top of the work tree, with the files the commit changed outside the record, and that
still exist, put in place of `{files}` where the value holds it (`make lint FILES="{files}"`, whose
target checks the Python files of `FILES` alone) and appended where it does not; a path that holds a
quote, a `$` or a backtick is not for the make form; a non-zero status refuses the complete with exit 2 and nothing written, the line
`T-0001 cannot complete: development.lint = "CMD" exited with status N` followed by the last 10 lines the
command said, and the Task stays started. A pass is silent; the key unset, the development off and a commit with no such file
run nothing. Only the
complete of a Task runs a check: the complete of a work item and `fgraph land`
run none.

```sh
fgraph add task "Add the show command" --parent S-0001 \
  --output "changed: cli.py" --check "make test"
# added T-0001 to S-0001
fgraph complete T-0001 --commit 677f9b0
# fgraph: error: T-0001 cannot complete: its check "make test" exited with status 2
fgraph complete T-0001 --commit 8c1d2e4
# fgraph: error: T-0001 cannot complete: its check "make test" exits 0 before its first work commit 8c1d2e4 -- nothing is written; if it is a guard, fgraph amend T-0001 --guard --deviation TEXT
```

#### fgraph add term

`fgraph add term` adds a term of the vocabulary, with its meaning, to the record. A term is never named as an id, in any case: `fgraph add term` refuses it, and a term
added before under such a name keeps its file.

```sh
fgraph add term f15 --means "a meaning"
# fgraph: error: 'f15' reads as the id F-0015: a term name is no id
```

### fgraph amend

`fgraph amend` rewrites a work item, a Feature or a Task, each part by its own option, in Backlog as it is and once started with `--deviation`, and a term in place. A work item still in Backlog is rewritten with `fgraph amend`: its title, its
description and each part of its criterion, each by its own option. A part
without its option stays as it was, and so do its Tasks and its place in the
queue:

```sh
fgraph amend S-0002 --then "fgraph status lists both kinds under Backlog"
# amended S-0002

fgraph show S-0002
# S-0002  Raise the kinds of work item fgraph adds from 1 to 2
#   bucket       backlog
#   given        a record with a Story
#   when         an Upkeep is added
#   then         fgraph status lists both kinds under Backlog
# Tasks (0)
```

`--title`, `--description`, `--given` and `--when` rewrite the other parts,
several in one call when given together; `--description ""` clears the
description, but amend refuses a Spike's description without
its `falsified by:` and `budget:` lines, a blank one included: exit 2, nothing
written, with the line `fgraph add spike` gives. An amend exits 2 and names
why when it names no part, when the title or a part of the criterion is
blank, when the work item is removed already and given anything but
`--external-name`, or completed and given anything but `--about` and
`--external-name`, or started and given no deviation, or when the record does not
hold it.

A completed work item takes `--about` and `--external-name` alone, with no `--deviation`, so a term
added after its landing still reaches it and `fgraph shortfall` lists it no
longer. Every other part of it stays as it was:

```sh
fgraph amend S-0001 --about gate
# amended S-0001
```

A completed Feature takes its terms the same way, `fgraph amend F-0001 --about gate`,
and its external name by `--external-name`, and no other part: its file changes in what is given
alone, and `fgraph shortfall` lists it no longer once it has its term. Every other amend of it is refused, exit 2, with nothing written.

`--external-name NAME` replaces the external name of a work item or a Feature, and
`--external-name none` takes it back, so the next `fgraph tracker push` creates a new
counterpart for it. Every state takes it: one in Backlog; a started or blocked one with
`--deviation`; a completed or removed one with no `--deviation`. A blank name, a name that is
no counterpart of the tracker the record names and a name another item holds are refused,
exit 2, with nothing written, as at the add; the name the item already holds is taken. An item
pointed at another counterpart has no last-written entry for it, so the next push writes its
state and tags over that counterpart:

```sh
fgraph amend S-0001 --external-name AB#123   # amended S-0001
fgraph amend S-0001 --external-name none     # amended S-0001
```

Once started, or blocked, a work item is amended with `--deviation TEXT`, the
change to what it was agreed to do: the part is rewritten and the text kept as
one deviation line in the same write and the same commit. `--realizes` is taken
too: a work item that is started is pointed at another criterion while it is
started, and `fgraph show` reads it at once. `--complexity`,
`--parent` and `--depends-on` stay of the Backlog alone, and `--deviation` given
for a work item in Backlog is refused. With the development on it is run in the
worktree of the work item, and on main it is refused naming that worktree:

```sh
fgraph amend S-0002 --then "fgraph status lists both kinds and their count" --deviation "the count was asked for"
# amended S-0002

fgraph show S-0002
# ...
# Knowledge (1)
#   deviation  2026-11-24 UTC  the count was asked for

fgraph amend S-0002 --then "fgraph status lists both kinds"
# fgraph: error: S-0002 is started: amend it with --deviation TEXT, what changes in what it was agreed to do
```

`--parent` puts a work item in Backlog under a Feature, and with the word
`none` takes it out of the one it is under, to stand alone; it is given alone
or beside the other parts:

```sh
fgraph amend S-0002 --parent F-0001
# amended S-0002

fgraph show F-0001
# F-0001  Raise the kinds of work a project tracks with fgraph from 1 to 5
#   bucket       backlog
# Criteria (2)
#   a developer sees every work item of the project by bucket
#   a developer adds every kind of work
# Work items (2)
#   S-0001  Raise the Stories fgraph lists under Backlog from 0 to 1  backlog
#   S-0002  Raise the kinds of work item fgraph adds from 1 to 2  backlog

fgraph amend S-0002 --parent none
# amended S-0002
```

The work item keeps its id, its Tasks and its entry in `queue.toml`, which an
amend never writes. Put under a Feature it is on no line of the Backlog and
starts where that entry orders it among the work items of the Feature; taken
out it is the line of the Backlog that entry places. One never placed follows
the placed ones as it was added. A `--parent` that names the Feature it is
under already moves it nowhere, and the amend is taken. An amend to another
parent or to none drops the criterion named, unless `--realizes` is given with
it.

The Feature it is put under takes it as it takes a work item added under it:
in Backlog, started or blocked. The one it is taken out of is in Backlog, as
the work item is. An amend with `--parent` exits 2, writes nothing and names
why:

- when the Feature it is put under is completed or removed;
- when the Feature it is taken out of is started, blocked or completed,
  whether the work item then stands alone or goes under another;
- when the record does not hold the Feature named;
- when the text is neither a Feature id nor `none`, naming both.

```sh
fgraph amend S-0003 --parent F-0001
# fgraph: error: S-0003 cannot be put under F-0001: F-0001 is completed already

fgraph amend S-0002 --parent none
# fgraph: error: S-0002 cannot be taken out of F-0001: F-0001 is started already

fgraph amend S-0002 --parent F-0009
# fgraph: error: no Feature F-0009 in the record

fgraph amend S-0002 --parent None
# fgraph: error: 'None' is neither a Feature id nor none: a Feature id is F- and a number
```

`fgraph amend` rewrites the Then of a Story or an Upkeep in Backlog between its
forms (S-0257): `--invariant`, once per invariant, or `--case 'INPUT=>OUTPUT'`,
once per case, two or more, in place of the Then it had, and `--then` turns
invariants or cases back into one state. The Given and the When stay, and `fgraph show` prints
the form last given. A started one takes them with `--deviation`, as any amend:

```sh
fgraph amend S-0002 --invariant "the first invariant" --invariant "the second invariant"
# amended S-0002

fgraph amend S-0002 --case "a=>b" --case "c=>d"
# amended S-0002

fgraph amend S-0002 --then "one state"
# amended S-0002

fgraph amend S-0002 --then T --invariant I
# fgraph amend: error: argument --invariant: not allowed with argument --then

fgraph amend S-0002 --invariant I
# fgraph: error: a Then stated in invariants takes 2 invariants or more, not 1

fgraph amend B-0001 --invariant I1 --invariant I2
# fgraph: error: B-0001 has no invariants: it states what is observed and expected, its steps and what it was seen on

fgraph amend S-0002 --rule R
# fgraph amend: error: --rule is renamed --invariant
```

Each refusal exits 2 and amends nothing; a Bug, a Spike, a Feature or a Task is
refused `--invariant` and `--case` naming the part.

`fgraph amend S-0002 --depends-on S-0003` replaces what it depends on and
`--depends-on none` takes it all away. An id that is no work item of the
record, a removed work item, the work item itself and a work item that depends
on it, directly or through others, are refused at the write with exit 2, and
nothing is written. The start of a Feature starts its first work item, and the
next work item a completion starts is that of its Feature: both are refused as
the start of that work item is, and say so.

`fgraph amend Q-0002 --hypothesis "..."` turns a Spike of options in Backlog into a question,
and `fgraph amend Q-0001 --option A --option B --measure M` states a Spike of yes or no in
Backlog as options, the options and measures given replacing those it had; `--measure` alone on
a Spike of options replaces its measures. Three refusals exit 2 and change nothing: `--option`
with no measure on a question (`a comparison takes 1 measure or more, not 0`), `--hypothesis`
beside `--option` or `--measure` (`--hypothesis is amended alone: not with --option or
--measure`) and `--measure` alone on a question (`--measure goes with --option, not
--hypothesis`); a Story or an Upkeep given a part of a Spike exits 2 (`S-0001 has no
hypothesis, options or measures: it states a Given / When / Then`), `--option` and `--measure`
beside `--means` too, and a part of another form, as `--given`, exits 2 (`Q-0002 has no given,
when or then: it states options compared on measures`). The item file keeps them as `options` and `measures` in its
criterion table, and a completed one its `decision` and `answer` beside them.

`fgraph amend` rewrites a Risk in Backlog as it rewrites a Story (S-0326): `--title`,
`--description`, `--complexity`, `--parent`, `--about` and `--depends-on`, and the parts of its
criterion, `--trigger`, `--impact` and `--response`, one alone or several together. A blank
`--trigger` or `--impact` exits 2 with `trigger is empty` or `impact is empty`, and a blank
`--response` clears the response. A part of another kind, `--given`, `--when`, `--then`,
`--invariant`, `--case`, `--hypothesis`, `--option`, `--measure`, `--observed`, `--expected`,
`--steps`, `--seen-on` or `--test`, exits 2 naming it and the parts a Risk states, as does
`--realizes`, which a Risk has no criterion to realize: `R-0001 has no realizes: a Risk realizes
no criterion`. `--depends-on` names the Story, Upkeep, Bug or Spike the Risk waits for, in place
of those it had, and `none` takes them away; a Risk, a Feature or an id the record lacks exits 2.

#### fgraph amend feature

A Feature still in Backlog is rewritten with `fgraph amend` too: its title
with `--title`, its description with `--description` and its criteria with
`--criterion`, given once per criterion as `fgraph add feature` takes it. The
criteria given replace the ones it had, whole: none is added to them. A part
without its option stays as it was, and so do its id, its work items and its
place in the queue:

```sh
fgraph amend F-0001 --title "Raise the kinds of work a project tracks with fgraph from 1 to 4" \
  --criterion "a developer sees every work item of the project by bucket" \
  --criterion "a developer adds a Story, an Upkeep, a Bug and a Spike"
# amended F-0001

fgraph show F-0001
# F-0001  Raise the kinds of work a project tracks with fgraph from 1 to 4
#   bucket       backlog
# Criteria (2)
#   a developer sees every work item of the project by bucket
#   a developer adds a Story, an Upkeep, a Bug and a Spike
# Work items (1)
#   S-0001  Raise the Stories fgraph lists under Backlog from 0 to 1  backlog
```

`--description ""` clears its description. An amend of a Feature exits 2,
writes nothing and names why:

- when it names no part;
- when the title or a criterion is blank;
- when it is given an option of a work item: `--given`, `--when`, `--then`,
  `--observed`, `--expected`, `--steps`, `--seen-on`, `--hypothesis` or `--parent`;
- when the Feature is completed or removed;
- when the Feature is started or blocked and given no `--deviation`, taken as
  for a work item;
- when the record does not hold it.

`--criterion` given to a work item is refused the same way: only a Feature
states criteria.

```sh
fgraph amend F-0001 --then "fgraph status lists it under Backlog"
# fgraph: error: F-0001 has no then: a Feature is amended by its title, its description, its criteria and its terms

fgraph amend F-0001 --title "Raise the kinds of work a project tracks with fgraph from 1 to 4"
# fgraph: error: F-0001 is started: amend it with --deviation TEXT, what changes in what it was agreed to do

fgraph amend S-0002 --criterion "a developer adds every kind of work"
# fgraph: error: S-0002 has no criteria: only a Feature states them
```

#### fgraph amend task

A Task still in Backlog is rewritten with `fgraph amend` too: its title with
`--title`, its output with `--output`, its check with `--check` and its
description with `--description`, a blank one clearing it. A part without its
option stays, and so do its id and its place among the Tasks. The Task of a
work item in Backlog, started or blocked is taken; a Task that is started or
blocked, of a started or blocked work item, takes `--description` with
`--deviation`, the deviation kept on the work item that holds it (B-0052), and a
started one takes `--output` with `--deviation` the same way (B-0183), and
`--guard` with `--deviation`, which makes its check a guard of the same command,
the deviation kept on the work item, so `fgraph complete` asks no red of it
(B-0280); a started Task with no check is refused with `a guard needs its
check: --guard is given with --check COMMAND`, and a started Task given its
title or its check is refused, since
its title and its check are amended in Backlog alone, and a blocked one given its
title, its output or its check, since its title, its output and its check are
amended in Backlog alone. A completed
Task is refused naming its state, and so is a part of a work item given to a
Task. `--check` is refused with the development off, as `fgraph add task`
refuses it, and for the Task of a Spike too:

```sh
fgraph amend T-0001 --output "fgraph status lists both kinds under Backlog"
# amended T-0001 of S-0001

fgraph amend T-0001 --description "name one more file" --deviation "the description names one more file"
# amended T-0001 of S-0001

fgraph amend T-0001 --output "the output without the directory word" --deviation "the output drops the word"
# amended T-0001 of S-0001

fgraph amend T-0001 --title "List both kinds"
# fgraph: error: T-0001 is started: its title and its check are amended in Backlog alone
```

#### fgraph amend term

The meaning of a term is changed in place with `fgraph amend` and `--means`:

```sh
fgraph amend gate --means "a check a work item passes before it lands"
```

The term keeps its relations and its day added, and the items and the knowledge lines about it
stay about it. The old meaning is kept in git alone, in the history of the record: the commit
says `amend term gate`, and no Decision line is written. It is written on `main` alone, as
`fgraph add term` is, and exits 2 writing nothing for a term the record lacks, a blank meaning, no
`--means`, another option beside it, and `--means` on the id of a work item, a Feature or a Task.
The meaning of a term of the process is reworded as that of any term is, and the amend prints
`amended gate`; a term of the process keeps its name and its side, which `--name` and `--side`
below refuse to change.

A term is renamed with `fgraph amend` and `--name`:

```sh
fgraph amend widget --name gadget
```

It prints `renamed widget to gadget`. The term keeps its meaning, its day added and its relations
under the new name, and every other term related to it, every work item and Feature about it, in
any state, and every knowledge line about it follow to the new name, all in one commit,
`rename term widget to gadget`; `fgraph about gadget` lists what `fgraph about widget` listed, and
`widget` is no term. The old name is kept in git alone. It is written on `main` alone, and exits 2
writing nothing for a term of the process, old or new, a term the record lacks, a new name the
record holds already or that is no term name, a started or blocked work item or Feature about the
term or holding a line about it (its file on its branch would conflict at the landing), another
option beside `--name` and `--name` on the id of a work item, a Feature or a Task.

A term of the project is given a category, and takes it back, with `fgraph amend` and `--category`:

```sh
fgraph amend customer --category actor
fgraph amend customer --category none
```

The first prints `gave customer the category actor` and the second `took back the category of
customer`. The category is one of `workflow`, `activity`, `actor` and `relation`, kept in the file of
the term as `category = "actor"`, written when it is set alone, so the file of a term with none is as
it was; the commit says `give term customer the category actor` or `amend term customer`. A term
with a category is no project term with no module: `fgraph shortfall` and `fgraph shortfall --since REF`
leave it out of `term-no-module`, and a term that nothing is about is still named. A rename keeps the
category. `fgraph add term` takes none. It is written on `main` alone, and exits 2 writing nothing,
with one line each: `gate cannot take a category: it is a term of the process` for a term of the
process on either side; `customer is of the category actor already`; `customer has no category` for
`none` on a term with none; `customer has the category actor: take it back with --category none` for
`--side process` on a term with one; `customer has no --means: --category is given alone` for another
part of the amend beside it; `S-0001 has no category: only a term is given one by it` for the id of
an item; the argparse line, naming the four words and `none`, for a word outside them; and
`customer is not given a category here: the branch wi/S-0001-the-title writes S-0001 alone` on the
branch of a work item. A record read by an fgraph older than this one is refused whole, as `PATH holds
no term: category is no key of the file`, once a term of it has a category: restart each `fgraph mcp`
and `fgraph watch` of that repository on the new version before the first category is written.

A term of the project is put on the side of the process, and back, with `fgraph amend` and
`--side`:

```sh
fgraph amend widget --side process
fgraph amend widget --side project
```

The first prints `put widget on the side of the process`, and `fgraph terms` then lists it under
`process`; the second takes it back and prints `put widget on the side of the project`. The side is
kept in the file of the term as `side = "process"`, written for the process alone, and the commit
says `put term widget on the side of the process`. A term put on the process is still amended,
renamed and removed, and a rename keeps its side. It is written on `main` alone, and exits 2
writing nothing, with one line each: `gate cannot be put on a side: it is a term of the process`
for one of the 22 names, either side; `widget is of the process already` (or `of the project`) for
a term on that side already; `widget has no --means: --side is given alone` for another part of
the amend beside `--side`; `S-0001 has no side: only a term is put on a side by it` for the id of
an item; and `widget is not put on a side here: the branch wi/S-0001-the-title writes S-0001
alone` on the branch of a work item.

### fgraph remove

`fgraph remove` takes a work item, a Feature, a Task or a term out of the record, with the reason, whether in Backlog or started, and deletes nothing. A work item filed by mistake or superseded is removed from the Backlog with
the reason. Nothing is deleted: it is kept with its Tasks, apart from the
flow, and `fgraph status` lists it under Removed:

```sh
fgraph remove S-0002 --reason "superseded by S-0003"
# removed S-0002

fgraph status
# Backlog (0)
# In Progress (0/3)
# Completed (0)
# Removed (1)
#   S-0002  Raise the kinds of work item fgraph adds from 1 to 2
#   superseded by S-0003
```

The heading Removed is listed only when a work item or a Feature is removed.
A remove exits 2 and names why when the reason is blank, when the work item
is completed or removed already, or when the record does not hold it. A
removed work item takes no Task, no amend and no move.

A work item removed with `--reason` and `--about` or `--governs`, the reason
is kept as a decision line of its own, with a ref (`S-0002#1`), no mark, the
terms of `--about` and the files of `--governs`; `fgraph knowledge --about TERM`
lists it and `fgraph show S-0002#1` prints it. It is added after the lines the
item holds. `fgraph show S-0002` prints that reason once, as its line under
Knowledge with the ref, and not again under `reason`; a removal with no line
prints its reason under `reason`. A Feature, a Task and a term are refused the
options, as is a remove with no `--reason`, exiting 2 with nothing written. A
work item removed before, or with neither option, holds no line: its reason is
read with `fgraph show` alone.

```sh
fgraph remove S-0002 --reason "run by hand, nothing to fix" --about gate --governs src/gate.py
# removed S-0002
```

A work item superseded by another names it, `--superseded-by ID`, in place of
the reason or beside it, in place of the free text of a reason such as
`superseded by S-0003`. `fgraph status` lists it under Removed with
`superseded by` on a line of its own below it, before the reason, when one is given, and `fgraph show` lists
it from both sides, the second read from the record:

```sh
fgraph remove S-0002 --superseded-by S-0003 --reason "refiled as a smaller step"
# removed S-0002

fgraph status
# ...
# Removed (1)
#   S-0002  Raise the kinds of work item fgraph adds from 1 to 2
#   superseded by S-0003, refiled as a smaller step

fgraph show S-0002
# S-0002  Raise the kinds of work item fgraph adds from 1 to 2
#   bucket       removed
#   superseded by S-0003
#   reason       refiled as a smaller step
#   ...

fgraph show S-0003
# S-0003  ...
#   bucket       backlog
#   supersedes   S-0002
#   ...
```

A remove with neither `--reason` nor `--superseded-by` is refused, naming both,
as is an id that is no work item of the record, the work item itself and a
removed work item, with exit 2 and nothing written. A Feature takes `--reason`
alone, and is refused `--superseded-by`.

A started or blocked work item is removed the same way, on main, where it was
started. With the development on it is read whole from the worktree of its
branch and saved removed on main alone, in one commit: its completed Tasks
are kept with their commits and its other Tasks are removed with it, for its
reason. It counts no more under `development.parallel`, so the next start is
taken. Of S-0001 holding T-0001 completed, T-0002 started and T-0003 in
Backlog, its branch holding the commits of its work:

```sh
fgraph remove S-0001 --reason "pivoted"
# removed S-0001
# left branch wi/S-0001-<slug> in <path>: main does not hold every commit of it

fgraph status
# ...
# Removed (1)
#   S-0001  Raise the Stories fgraph lists from 0 to 1
#   pivoted

fgraph show S-0001
# ...
#   T-0001  <its title>
#     bucket           completed
#     commit           <sha>
#   ...
#   T-0002  <its title>
#     bucket           removed
#     reason           pivoted
#   ...
#   T-0003  <its title>
#     bucket           removed
#     reason           pivoted
#   ...
```

The branch and its worktree are left while they hold work main does not, for
the developer to remove by hand once it is not wanted, with `git worktree
remove <path>` and `git branch -D wi/S-0001-<slug>`. A work item removed right
after its clean start, whose branch main holds whole, loses both: the remove
says `removed branch wi/S-0001-<slug> in <path>` after `removed S-0001`. Run in
the worktree of the work item, the remove is refused naming main, `S-0001 is
removed on main, in <path>: <worktree> is on wi/S-0001-<slug>`.

A Task of a started work item -- in Backlog, started or blocked -- is removed
the same way, with its reason, in the worktree of its work item once the
development is on. It is kept in the file of its work item as removed, counts
in no progress, and is no Task left to complete before its work item lands.
Of S-0001 holding T-0001 started and T-0002 and T-0003 in Backlog:

```sh
fgraph remove T-0002 --reason "not needed"
# removed T-0002 of S-0001

fgraph remove T-0001 --reason "folded into T-0003"
# removed T-0001 of S-0001

fgraph status
# ...
#   S-0001  0/1 T  Raise the Stories fgraph lists under Backlog from 0 to 1
# ...

fgraph show S-0001
# ...
#   T-0002  <its title>
#     bucket           removed
#     reason           not needed
# ...

fgraph remove T-0002 --reason "not needed"
# fgraph: error: T-0002 is removed already
```

The remove of a Task is refused with exit 2 and nothing written when its work
item is in Backlog, blocked, completed or removed, when the Task is completed
or removed already, when the reason is blank, and when `--superseded-by` is
given: a Task takes `--reason` alone.

A Feature still in Backlog is removed the same way, `fgraph remove` with its
id and the reason, and its work items are removed with it, each for the same
reason: a Feature is to its work items what a work item is to its Tasks, and
a removed work item keeps its Tasks. A started or blocked Feature is removed
the same way once no work item of it is started: its started time and its
block are dropped, a work item of it in Backlog is removed with it for the
same reason, and a completed one stays as it is, still Completed under it.
Nothing is deleted. `fgraph status` lists the Feature under Removed with its
reason on a line of its own below it, after the removed work items, and its work items on no line of their
own; `fgraph show` of it lists its bucket, its reason and its work items,
each in its own state. Here F-0001 holds S-0001 and S-0004, both in Backlog:

```sh
fgraph remove F-0001 --reason "dropped from the plan"
# removed F-0001

fgraph status
# Backlog (0)
# In Progress (0/3)
# Completed (0)
# Removed (2)
#   F-0001  Raise the kinds of work a project tracks with fgraph from 1 to 5
#   dropped from the plan
#   S-0002  Raise the kinds of work item fgraph adds from 1 to 2
#   superseded by S-0003

fgraph show F-0001
# F-0001  Raise the kinds of work a project tracks with fgraph from 1 to 5
#   bucket       removed
#   reason       dropped from the plan
# Criteria (2)
#   a developer sees every work item of the project by bucket
#   a developer adds every kind of work
# Work items (2)
#   S-0001  Raise the Stories fgraph lists under Backlog from 0 to 1  removed
#   S-0004  Raise the Stories fgraph lists under InProgress from 0 to 1  removed
```

Removed lists the last removed first, a Feature among the work items by the
time it was removed. The line of a removed Feature holds no progress: its reason stands in its
place, on a line of its own below it. The Feature and its work items are one write and one commit of the
record, `fgraph: remove F-0001 in the record`. A work item of it that was
removed before stays as it was, with the reason it had, and a completed one
stays Completed; neither is listed on a line of its own once its Feature is
removed. A work item removed
under a Feature that is not removed keeps its line under Removed.

A remove of a Feature exits 2 and names why, with nothing written:

- when the reason is blank;
- when the Feature is completed or removed already: a started or blocked
  Feature is removed as one in Backlog is;
- when a work item of it is started, naming the first such one, or completed
  under a Feature never started, as under a Feature whose work items were
  started before a Feature had a state;
- when the record does not hold it;
- in the worktree of a work item, whose branch writes that work item alone.

```sh
fgraph remove F-0001 --reason "dropped from the plan"
# fgraph: error: F-0001 cannot be removed: S-0001 is started already

fgraph remove F-0001 --reason "dropped from the plan"
# fgraph: error: F-0001 is completed already
```

A removed Feature takes no move, no amend and no work item, added under it
or put under it; each exits 2 with nothing written:

```sh
fgraph start F-0001
# fgraph: error: F-0001 is removed already

fgraph amend S-0005 --parent F-0001
# fgraph: error: S-0005 cannot be put under F-0001: F-0001 is removed already
```

A term nothing names is removed with `fgraph remove NAME --reason TEXT`, on main alone like
the add; it prints `removed NAME`, its file is deleted and its commit is `fgraph: remove term
NAME: REASON in the record`. It is refused, exit 2 and nothing written, for a term an item
(whatever its bucket) or a knowledge line is about, a term another term names with `is-a` or
`part-of`, a term a declared relation names at either end or as its name, a term of the process
and a call with `--superseded-by`; a knowledge line is never
removed, so a term a line is about stays.

`fgraph remove R-0001 --reason TEXT` removes a Risk in Backlog as it removes a Story (S-0326):
`fgraph show` then prints its bucket `removed` and its reason, a second remove or an amend is
refused as `R-0001 is removed already`, and a blank reason exits 2. `--superseded-by` is refused,
`R-0001 is a Risk: it is removed with --reason alone`. `--about` and `--governs` keep the reason
as a decision line, as for a work item. `fgraph remove F-0001` removes the open Risks under the
Feature in Backlog with it, for the same reason, as it removes a work item; a Risk removed before
stays with its reason, a completed Risk stays completed with its answer, and a Risk standing alone
or under another Feature is left as it is. A Feature with a started or blocked Risk, or a started
work item, is refused first, and its Risks stay open. `fgraph status` lists a Risk removed under
Removed with its reason, as any item (S-0318). A started or blocked Risk is removed on main, as a
started Story is: `fgraph remove` run in its worktree exits 2 and writes nothing, and names the
checkout on main and the branch of the worktree, as `R-0001 is removed on main, in <checkout>:
<worktree> is on wi/R-0001-<slug>`.

### fgraph reorder

`fgraph reorder` orders the Backlog by putting one item right before another. The Backlog is a queue: `fgraph status` lists it in the order the work is to
be pulled. A work item joins the end of the queue when it is added, whatever
its kind, and so does a Feature; `fgraph reorder` puts one right before
another:

```sh
fgraph status --backlog
# Backlog (2)
#   S-0002  []  Raise the kinds of work item fgraph adds from 1 to 2
#   U-0002  []  Cut the lines one kind of work item holds from 885 to 250
# In Progress (0/3)
# Completed (0)

fgraph reorder U-0002 --before S-0002
# moved U-0002 before S-0002

fgraph status --backlog
# Backlog (2)
#   U-0002  []  Cut the lines one kind of work item holds from 885 to 250
#   S-0002  []  Raise the kinds of work item fgraph adds from 1 to 2
# In Progress (0/3)
# Completed (0)
```

A Feature is placed in the queue as a work item is: `fgraph reorder` takes
its id on either side. Here a second Story, S-0003, was added under the
Feature; the Story that stands alone is put before the Feature, then the
Feature before it again:

```sh
fgraph reorder S-0002 --before F-0001
# moved S-0002 before F-0001

fgraph status --backlog
# Backlog (2)
#   S-0002  []  Raise the kinds of work item fgraph adds from 1 to 2
#   F-0001  [2 W]  Raise the kinds of work a project tracks with fgraph from 1 to 5
# In Progress (0/3)
# Completed (0)

fgraph reorder F-0001 --before S-0002
# moved F-0001 before S-0002

fgraph status --backlog
# Backlog (2)
#   F-0001  [2 W]  Raise the kinds of work a project tracks with fgraph from 1 to 5
#   S-0002  []  Raise the kinds of work item fgraph adds from 1 to 2
# In Progress (0/3)
# Completed (0)
```

A work item under a Feature is on no line of the Backlog, so it is reordered
among the work items of its Feature alone: `fgraph reorder` puts it right
before another work item of the same Feature, whatever the bucket of the
Feature. That order is the one the work items of the Feature start in, and
`fgraph show` of the Feature lists its work items in Backlog in it; the
others stay where their kind and number put them:

```sh
fgraph reorder S-0003 --before S-0001
# moved S-0003 before S-0001

fgraph show F-0001
# F-0001  Raise the kinds of work a project tracks with fgraph from 1 to 5
#   bucket       backlog
# Criteria (2)
#   a developer sees every work item of the project by bucket
#   a developer adds every kind of work
# Work items (2)
#   S-0003  Raise the Upkeeps fgraph lists under Backlog from 0 to 1  backlog
#   S-0001  Raise the Stories fgraph lists under Backlog from 0 to 1  backlog
```

A reorder exits 2 and names why:

- when one of the two is not in Backlog: a Feature that is in progress or
  completed is refused as a started work item is, and so is an id the record
  does not hold;
- when an item is put before itself;
- when a text is neither a work item id nor a Feature id;
- when a work item under a Feature is put before an item outside its Feature
  -- a work item standing alone, a Feature, a work item of another Feature --
  or such an item is put before it. The refusal names the Feature:

```sh
fgraph reorder S-0003 --before S-0002
# fgraph: error: S-0003 is under F-0001: it is reordered among the work items of F-0001 alone
```

The order given is kept as `queue.toml` in the record, apart from the item
files: one list, `backlog`, of the ids of the work items and of the Features
placed.

```toml
backlog = [
    "F-0001",
    "S-0002",
    "S-0003",
    "S-0001",
]
```

Two orders are read from that list and no other. The ids of the work items
standing alone and of the Features give the order of the lines of the
Backlog: F-0001, then S-0002. The ids of the work items under one Feature
give the order they start in: S-0003, then S-0001. Where a work item under a
Feature stands among the others says nothing. A reorder writes the whole
Backlog as it is then listed and moves one id in it, leaving every other
where it was, so each of the two orders is kept when the other changes. An
id never placed follows the placed ones: the lines of the Backlog as they
were added, then the work items under a Feature as they were added.

### fgraph start

`fgraph start` starts a work item, a Feature (through its first work item) or a Task, and with no id the first item of the Backlog that can start. Start a Story once it has a Task, then start its Tasks one by one. `fgraph
start` takes a Story id or a Task id, or none, and then the first `fgraph status`
marks; with the development on, the start of a Story names its branch:

```sh
fgraph start S-0001
# started S-0001
# branch wi/S-0001-raise-the-stories-fgraph in /src/project.worktrees/S-0001-raise-the-stories-fgraph

fgraph start T-0001
# started T-0001 of S-0001

fgraph status
# Backlog (0)
# In Progress (1/3)
#   S-0001  0/1 T  0d  Raise the Stories fgraph lists under Backlog from 0 to 1
#     => T-0001  Add the show command to src/flowgraph/cli.py, listing a Story
# Completed (0)
```

`fgraph start T-nnnn` of a Task whose check already passes before any work starts it and
says so on stderr, as a warning, the stdout line unchanged and the exit status 0:
`fgraph: warning: T-0001 starts with its check already passing: make test exits 0 before any work, so fgraph complete refuses it when its commit changes no file under development.test_paths; if the check is meant to pass on its first run, fgraph amend T-0001 --guard --deviation TEXT`.
The check runs once, silently, through the red runner before the start, in the worktree of the
work item, else the folder of the command. A guard, a Task with no check and a Task whose check
fails print no warning; the tool start of `fgraph mcp` gives the same warning on stderr.

`fgraph start` with no id starts the first of them, the `next_to_start` of the
JSON: the Backlog is a stack `fgraph reorder` reorders, and the start takes its
top that can start (S-0121). It says and does what `fgraph start` of that id
does: a Feature on top starts with its first work item, and `--slug` and
`--agent` are read as with an id. With the development on, a work item in
Backlog of a started Feature comes before the lines of the Backlog, and a line
not planned is passed over. With it off, the first line that waits for nothing
is taken, and one that holds no Task is refused in the words of its start. When
no line can start, it exits 2 and writes nothing, and names the first line of
the Backlog, whose own start says why.

```sh
fgraph start
# started S-0003
# branch wi/S-0003-a-third-title in /src/project.worktrees/S-0003-a-third-title
# fgraph: error: nothing to start: no line of the Backlog can start now -- fgraph start S-0002 says why its first line cannot
# fgraph: error: nothing to start: the Backlog is empty
```

The development limits the work items started at once when the record says
how many:

```toml
[development]
enabled = true
parallel = 1
```

`parallel` is how many work items are started at once, a whole number of 1 or
more. The started work items are those of every kind -- Story, Upkeep, Bug,
Spike -- that `fgraph status` lists under InProgress. With as many started
already, the start of one more exits 2 naming the key, its number and each
started work item; nothing is written and no branch is made:

```sh
fgraph start S-0002
# fgraph: error: S-0002 cannot start: development.parallel = 1, started already: S-0001
```

It starts once one of them is completed or landed. The key has no default:
left out, it limits nothing, and `limits.started` alone limits the started work
items, 3 when that is left out too (below). It is a key of the
development, so it limits nothing with the development off. The start of a
Task is neither counted nor limited by it: a Story has one started Task at a
time whatever the key, as shown further down. The start of a Feature starts
one work item, so it is refused as the start of that one is, naming the
Feature (further down). The next work item of a Feature, which the completion
of the one before starts, stays in Backlog when the key refuses it, and the
completion stands (under fgraph complete).

A start is refused as well when its Tasks
name a file the Tasks of a started work item name, whatever its folder: a word
with a slash or an extension: it exits 2 in one line naming the file and that
work item, nothing started. A glob word such as `test_*.py` names no file, so two work items
whose Tasks name the same glob start side by side (B-0171). A file under a path of `development.shared_paths`
(`README.md, docs/` by default) refuses nothing, every pair of work items names
them (S-0168, B-0129):

```sh
fgraph start S-0002
# fgraph: error: S-0002 cannot start: its Tasks name src/a.py, which the Tasks of S-0001, started, name too: land S-0001 first, or name src/a.py after Read only: in a Task that does not change it
```

A name that no Task changes is named after the `Read only:` mark of a Task description, in either Task, and the start then passes (B-0246).

A work item under InProgress is listed with its progress, `0/1 T`: its Tasks
completed of all it holds. One of three completed reads `1/3 T`, so two are
still to be completed; a started or a blocked Task is not completed yet. A
removed Task is not counted at all (`fgraph remove`).

Under it comes the Task being worked, marked `=>`: the started Task of the
work item. A Task in Backlog or completed is not listed, and a Task line does
not count toward the top of a heading (below).

A started work item that holds a Task, with every Task completed, is ready for
review, and `fgraph status` marks it `@` in the first column of its line, beside
`~` and `!`. `fgraph watch` shows it the same, with the development on or
off, alone or under a started Feature. A work item with no Task, or with a Task
still in Backlog, started or blocked, is not marked, and nor is the line of a
Feature. The mark is read from the Tasks at each listing and kept in no file:

```sh
fgraph status
# Backlog (0)
# In Progress (2/3)
# @ S-0001  1/1 T  0d  Raise the Stories fgraph lists under Backlog from 0 to 1
#   S-0002  1/2 T  0d  Add the show command to src/flowgraph/cli.py
# Completed (0)
```

With the development on and `development.branch_max` set to an age such as
`1d`, a line of its own below the line of a started or blocked work item says so
once more than that many days have passed since it was started. It is a word and no
refusal: nothing is held back for an old branch.

```sh
fgraph status
# Backlog (0)
# In Progress (1/3)
#   S-0001  1/2 T  2d  Raise the Stories fgraph lists
#   its branch is older than 1d
# Completed (0)
```

When the record is inside a git work tree, starting a Story commits its file
alone as `fgraph: start S-0001 in the record`, as fgraph commits every write
(below). With the development on it then checks out the branch
`wi/<id>-<slug>` at that commit in a worktree beside the checkout,
`<parent>/<checkout>.worktrees/`. The slug is the first four words of the
title, lower-cased and kept to their letters and digits; `--slug
branch-on-start` gives another. Outside a work tree the Story starts as
before and, with the development on, fgraph warns that no branch was made. A
git step refused exits 2 and names the git command: a commit refused puts the
file back as it was, a worktree refused leaves the start committed.

A start whose branch is there already is refused before it writes: nothing is
written and the Story stays in Backlog. Delete the branch or give another
`--slug`; the start takes over no branch that is there.

```sh
git branch wi/S-0001-branch-on-start
fgraph start S-0001 --slug branch-on-start
# fgraph: error: S-0001 cannot start: the branch wi/S-0001-branch-on-start is there already -- delete it or give another --slug
```

The rules of a branch that follow are those of a record with the development
on: with it off fgraph makes no branch `wi/<id>-<slug>` and no worktree, so
every write is taken on `main`. A start given `--slug` then exits 2 naming the
key, of a work item as of a Feature, and starts nothing:

```sh
fgraph start S-0001 --slug branch-on-start
# fgraph: error: S-0001 takes no --slug: the development is off, so its start makes no branch -- set development.enabled = true in /src/project/.fgraph/config.toml
```

A start can name the agent the work item is handed to, with `--agent`: one
opaque word of at most 32 letters, digits and `. _ : / -`, which fgraph does
not interpret. The started work item holds it, the completed one keeps it,
`fgraph show` lists it on a line `agent`, `fgraph status` lists it as
`[sonnet-a1]` between the progress and the title, and every work item of
`fgraph status --format json` holds `agent`, the name or `null`. On a Feature
the agent goes to the first work item the Feature starts. The start is read
with the development on: it exits 2 and writes nothing for a Task, for a name
that is no agent and with the development off, naming the key. A second start
of a work item an agent holds is refused naming it, and of two starts run at
one time one holds the work item, by the lock of a write (B-0035). The start a
completion, a landing or an unblock makes names no agent:

```sh
fgraph start S-0001 --agent sonnet-a1
fgraph status               # the line:  S-0001  0/1 T  [sonnet-a1]  Raise the Stories fgraph lists
fgraph show S-0001          # the line: agent  sonnet-a1
fgraph start T-0001 --agent sonnet-a1
# fgraph: error: --agent names the agent of a work item: T-0001 is a Task
fgraph start S-0001 --agent opus-b2
# fgraph: error: S-0001 is started already: sonnet-a1 holds it
```

On the branch of a started Story, `wi/S-0001-<slug>`, fgraph writes that
Story alone: its Tasks are added, started and completed there. A Task for
another Story, a new Story or a reorder of the Backlog exits 2 there and
names the Story the branch owns:

```sh
fgraph add task "Add the show command" --parent S-0002 --output "changed: cli.py"
# fgraph: error: S-0002 is not written here: the branch wi/S-0001-raise-the-stories-fgraph writes S-0001 alone
```

A Story starts on main alone, with the development on or off. `fgraph start`
of a Story exits 2 in a work tree on any other branch, with nothing written
and no branch made, and names the work tree to start it in:

```sh
fgraph start S-0002
# fgraph: error: S-0002 starts on main, in /src/project: /src/project.worktrees/S-0001-raise-the-stories-fgraph is on wi/S-0001-raise-the-stories-fgraph
```

The start of a Task is not checked against main: a Task starts on the branch
of its Story. A Feature starts on main alone as a Story does, since its start
starts its first work item (further down).

A Task of a started Story that has a worktree is written there: added,
started and completed in it, and its block and its unblock are written there
too. On main the same write exits 2 and names the worktree, and so do the
block and the unblock of its Task, whatever the copy of main holds of the Task:

```sh
fgraph add task "Add the show command" --parent S-0001 --output "changed: cli.py"
# fgraph: error: S-0001 is started: its Tasks are written in its worktree, /src/project.worktrees/S-0001-raise-the-stories-fgraph
fgraph unblock T-0001
# fgraph: error: S-0001 is started: its Tasks are written in its worktree, /src/project.worktrees/S-0001-raise-the-stories-fgraph
```

A started Story whose branch has no worktree is written on main as before,
and so is one started with the development off, which has no branch.

`fgraph status` and `fgraph show` on main read a started Story where its Tasks
are written: they list the Tasks of the Story as its worktree holds them,
committed or not, so the progress, the Task being worked and the bucket and
the commit of each Task are current before the landing. A worktree that holds
no file of the Story leaves both to read it from the record of main:

```sh
cd /src/project.worktrees/S-0001-raise-the-stories-fgraph
fgraph start T-0001
# started T-0001 of S-0001
# fgraph: warning: T-0001 starts with its check already passing: make test exits 0 before any work, so fgraph complete refuses it when its commit changes no file under development.test_paths; if the check is meant to pass on its first run, fgraph amend T-0001 --guard --deviation TEXT

cd /src/project
fgraph status
# Backlog (0)
# In Progress (1/3)
#   S-0001  0/1 T  0d  Raise the Stories fgraph lists under Backlog from 0 to 1
#     => T-0001  Add the show command to src/flowgraph/cli.py, listing a Story
# Completed (0)

fgraph show S-0001
# ...
# Tasks (1)
#   T-0001  Add the show command to src/flowgraph/cli.py, listing a Story
#     bucket           in-progress
#     expected output  changed: src/flowgraph/cli.py gains the show command
```

Run in the worktree of a Story, `fgraph status` and `fgraph watch` list the record of main
there, each started Story read from its own worktree, and `fgraph show` reads the record of
that worktree.

`fgraph show` then names the bucket of the Story and of each Task that has
left Backlog (`    bucket           in-progress`). A start exits 2 and names
why when the Story has no Task, when a Task's Story is still in Backlog, when
the item is started or completed already, or when the record does not hold
it.

A Story holds at most one started Task. Starting a second one exits 2 and
names the started Task, until that one is completed or blocked:

```sh
fgraph start T-0002
# fgraph: error: T-0002 cannot start: T-0001 is started -- complete or block it first
```

`fgraph start` takes a Feature, and starts its first work item with it:

```sh
fgraph start F-0001
# started F-0001 with S-0001
```

A Feature is to its work items what a work item is to its Tasks, the
principle the developer's words of 2026-11-21 were filed under (F-0002): it
does not start without one, and its work item does not start before it. Its
work items start side by side, as many as `[limits] started` and
`[development] parallel` allow (below), which replaces the one-by-one start of the same decision. The first work item is the first of its work
items in Backlog in the order they start in, the one `fgraph reorder` gives
them (under fgraph reorder); a Feature that already holds completed work items starts with
the next one. The Feature and that work item are started in one write and one
commit, `fgraph: start F-0001 in the record`. The work item is started as any
other: with the development on it gets its branch and its worktree, `--slug`
naming the branch, and the start is made on main alone:

```sh
fgraph start F-0001
# started F-0001 with S-0001
# branch wi/S-0001-raise-the-stories-fgraph in /src/project.worktrees/S-0001-raise-the-stories-fgraph
```

A completed Feature takes no start and no work item added under it; each
exits 2 with nothing written:

```sh
fgraph start F-0001
# fgraph: error: F-0001 is completed already

fgraph add story "Raise the Stories fgraph lists under Completed from 0 to 1" \
  --given "a started Story" --when "it is completed" \
  --then "fgraph status lists it under Completed" --parent F-0001
# fgraph: error: F-0001 is completed already
```

The start of a Feature exits 2 and names why, with nothing written and no
branch made:

- when it is started already: `F-0001 is started already`;
- when it is blocked: `F-0001 is blocked: unblock it first`;
- when it is completed: `F-0001 is completed already`;
- when it has no work item in Backlog:
  `F-0001 has no work item in Backlog to start with`;
- when its first work item has no Task:
  `F-0001 cannot start: S-0001 has no Task to start with`;
- with the development on, when its first work item in start order has no Task (a Feature
  needs Tasks on its first work item alone; a later one with none is refused at its own
  start): `F-0001 cannot start: S-0001 has no Task to start with`;
- with `development.driver` set to `agent`, when a work item of it in Backlog
  has no complexity, the first in start order named:
  `F-0001 cannot start: S-0002 has no complexity to start with: set it with fgraph amend S-0002 --complexity low, medium or high`;
- with the development on, when the branch of its first work item is there
  already:
  `F-0001 cannot start: the branch wi/S-0002-<slug> is there already -- delete it or give another --slug`;
- when `[development] parallel` refuses one more started work item:
  `F-0001 cannot start: development.parallel = 1, started already: S-0002`.

When the first work item of a Feature names a file that the Tasks of a started work item name too,
the start of the Feature is refused naming that file and the started work item, and the way out:
land that work item first, or name the file after `Read only:` in a Task that does not change it:

```sh
fgraph start F-0001
# fgraph: error: F-0001 cannot start: its work item S-0002 names src/a.py, which the Tasks of S-0001, started, name too: land S-0001 first, or name src/a.py after Read only: in a Task that does not change it
```

A work item does not start before its Feature. `fgraph start` of a work item
in Backlog under a Feature exits 2 naming the Feature and the command that starts it while the Feature is
not started. Once it is, the work items of the Feature start side by side:
`fgraph start` of a second Story, S-0002, under the started F-0001 succeeds
and names its branch, and with `[development] parallel = 2` the start of a
third, S-0003, is refused naming the key and the started work items:

```sh
fgraph start S-0001
# fgraph: error: S-0001 cannot start: F-0001 is not started: fgraph start F-0001 starts it

fgraph start S-0002
# started S-0002
# branch wi/S-0002-<slug> in <path>

fgraph start S-0003
# fgraph: error: S-0003 cannot start: development.parallel = 2, started already: S-0001, S-0002
```

Two keys of `[limits]` refuse a start or a hand the same way, with exit 2 and
nothing written: `limits.started` is the most work items started at once, a
blocked one not counted, whether the development is on or off, and
`limits.agent` is the most work items in progress one agent holds.
`limits.started` is 3 when it is left out, `development.parallel` set or not,
and `all` lifts it; `limits.agent` has no default. The two keys go
together as follows: `limits.started` is the limit of the work in progress and
counts no blocked work item; `development.parallel` is an optional
limit of the development that counts them, checked first, and a start is
refused by whichever of the two is reached. So a `parallel` above 3 takes
effect only with `limits.started` written as high or as `all`.

```sh
fgraph start S-0003
# fgraph: error: S-0003 cannot start: limits.started = 2, started already: S-0001, S-0002

fgraph hand S-0002 --agent sonnet-a1
# fgraph: error: S-0002 cannot be handed to sonnet-a1: limits.agent = 1, held already: S-0001
```

The completion of S-0001 starts the next one by itself (under fgraph complete), beside those
still started; `fgraph start S-0003` is for the one a completion left in
Backlog. Both keys limit them, the start a completion makes too, and count
every started work item of the record, those under a Feature among them;
`parallel` left out, `limits.started` alone does. The unblock of a Feature starts a
work item only when none of it is started.

### fgraph block

`fgraph block` blocks a started work item, Task or Feature, with the reason and who or what it waits on. A started Task that cannot go on is blocked, with the reason and who or what
it waits on. It stays in InProgress and `fgraph show` lists it as blocked:

```sh
fgraph block T-0001 --reason "the review is not back" --waiting-on "the reviewer"
# blocked T-0001 of S-0001

fgraph show S-0001
# ...
# Tasks (1)
#   T-0001  Add the show command to src/flowgraph/cli.py, listing a Story
#     bucket           in-progress, blocked
#     reason           the review is not back
#     waiting on       the reviewer
#     expected output  changed: src/flowgraph/cli.py gains the show command
```

`fgraph status` lists a blocked Task under its work item too, marked `!`, with what it waits on and the reason of the block on a line of its own
below it, beginning under its id:

```sh
fgraph status
# Backlog (0)
# In Progress (1/3)
#   S-0001  0/1 T  0d  Raise the Stories fgraph lists under Backlog from 0 to 1
#     !  T-0001  Add the show command to src/flowgraph/cli.py, listing a Story
#        waiting on the reviewer: the review is not back
# Completed (0)
```

A block exits 2 and names why when the Task is still in Backlog, blocked
already or completed, when the reason or what it waits on is blank, when the
text is no id, or when the record does not hold the Task. With the development
on, run on `main` for a Task of a started Story that has a worktree, it names
that worktree: `S-0001 is started: its Tasks are written in its worktree, <path>`.
A blocked Task is not started or completed, and its Story is not completed,
while it is blocked. `fgraph block` and `fgraph unblock` take a started work
item of any kind (next) and a started Feature too (below).

A started work item that cannot go on is blocked the same way, a Story, an
Upkeep, a Bug or a Spike, with the reason and who or what it waits on. It
stays in InProgress, marked `!` with what it waits on, its Tasks being worked
under it, and `fgraph show` lists it as blocked:

```sh
fgraph block S-0001 --reason "no key" --waiting-on "developer"
# blocked S-0001

fgraph status
# Backlog (0)
# In Progress (0/3)
# ! S-0001  0/1 T  0d  Raise the Stories fgraph lists under Backlog from 0 to 1
#   waiting on developer: no key
# Completed (0)

fgraph show S-0001
# S-0001  Raise the Stories fgraph lists under Backlog from 0 to 1
#   bucket       in-progress, blocked
#   reason       no key
#   waiting on   developer
# ...
```

It is one write and one commit, `fgraph: block S-0001 in the record`; with the
development on it is written in the worktree of the work item, as its Tasks
are, and refused on main naming that worktree. No Task of a blocked work item
moves: its start, complete, block and unblock exit 2 naming the block, `T-0001
cannot start: S-0001 is blocked, waiting on developer: unblock it first`,
while a Task is still added to it and a line still noted. Its start, complete,
hand and landing exit 2 with `S-0001 is blocked: unblock it first`, its remove
with `S-0001 is blocked`, its amend being taken with `--deviation` as for a
started one, and it counts against
`development.parallel` as a started one does. A block exits 2 when the work
item is in Backlog, blocked already, completed or removed, or the reason or
what it waits on is blank; an unblock when it is not blocked. `fgraph unblock
S-0001` takes it back to started, with what it held, says `unblocked S-0001`
and commits `fgraph: unblock S-0001 in the record`.

A blocked Task marks its Feature: while the started work item of a Feature
holds a blocked Task, `fgraph status` lists the Feature with `!` before its
id, in the first column of its line, and puts what that Task waits on on a line of its
own below it, beginning under its id, as the line of the Task does:

```sh
fgraph block T-0001 --reason "the review is not back" --waiting-on "the reviewer"
# blocked T-0001 of S-0001

fgraph status
# Backlog (1)
#   S-0002  []  Raise the kinds of work item fgraph adds from 1 to 2
# In Progress (1/3)
# ! F-0001  0/1 W  Raise the kinds of work a project tracks with fgraph from 1 to 5
#   waiting on the reviewer: the review is not back
#     S-0001  0/1 T  0d  Raise the Stories fgraph lists under Backlog from 0 to 1
#       !  T-0001  Add the show command to src/flowgraph/cli.py, listing a Story
#          waiting on the reviewer: the review is not back
# Completed (0)
```

The mark is derived at each listing, from the Tasks of the started work item,
and kept in no file: the file of the Feature and the file of the work item
hold nothing of it, and `fgraph unblock T-0001` takes it away. A started Task
beside the blocked one does not lift it: the Feature is marked as long as its
started work item holds a blocked Task, and names what the first of them
waits on, in the order the file of the work item holds them. The id of the
Feature stays in its column, and the lines of the work item and of the Task
under it are written as under any Feature. On a terminal the line is cut to
the width as any line of the status, so the mark is kept and what is waited
on is what the cut takes first. A blocked work item under a started Feature
marks it the same way, with what that work item waits on, before what a Task
of it waits on. A Feature is blocked itself with `fgraph block` too (below).

A started Feature that cannot go on is blocked, with the reason and who or
what it waits on, as a Task is: `fgraph block` takes the id of a Feature. It
stays under InProgress. `fgraph status` lists it with `!` before its id and
what it waits on on a line of its own below its title, the look of a Feature marked by a blocked
Task (above), and `fgraph show` lists it as blocked, with its reason and what
it waits on. Here F-0001 holds S-0001, started, and S-0003 in Backlog:

```sh
fgraph block F-0001 --reason "the budget is not agreed" --waiting-on "the sponsor"
# blocked F-0001

fgraph status
# Backlog (1)
#   S-0002  []  Raise the kinds of work item fgraph adds from 1 to 2
# In Progress (1/3)
# ! F-0001  0/2 W  Raise the kinds of work a project tracks with fgraph from 1 to 5
#   waiting on the sponsor: the budget is not agreed
#     S-0001  0/1 T  0d  Raise the Stories fgraph lists under Backlog from 0 to 1
# Completed (0)

fgraph show F-0001
# F-0001  Raise the kinds of work a project tracks with fgraph from 1 to 5
#   bucket       in-progress, blocked
#   reason       the budget is not agreed
#   waiting on   the sponsor
# Criteria (2)
# ...
```

Only a started Feature is blocked. The block is a state of the Feature, kept
in its file with its reason, what it waits on and the time it is blocked
since, where the mark of a blocked Task is derived and kept in no file. It is
one write and one commit, `fgraph: block F-0001 in the record`, made on main
alone as every write of a Feature. Its own block comes before that of a Task
of its work item: while both are blocked, the line of the Feature names what
the Feature waits on, and the line of the Task what the Task waits on.

While a Feature is blocked no further work item of it starts, and its started
one goes on: its Tasks are written as before, and it is completed and landed
as before. `fgraph start` of a work item of it in Backlog exits 2 naming the
block, and the completion of its started one stands and says the next one is
not started:

```sh
fgraph start S-0003
# fgraph: error: S-0003 cannot start: F-0001 is blocked, waiting on the sponsor: unblock it first

fgraph complete S-0001 --commit 677f9b0
# completed S-0001 at 677f9b0
# not started: S-0003 cannot start: F-0001 is blocked, waiting on the sponsor: unblock it first
```

`fgraph land S-0001` says the same after `landed S-0001 at 3e9ae5c` and its
`run:` line. The
completion of its last work item completes a blocked Feature as it completes
a started one (under fgraph complete): the block holds back a start, never a completion. The
alternative, that every write under a blocked Feature is refused, the Tasks
of its started work item among them, was shown with the plan of S-0056 and
not taken.

A block of a Feature exits 2 and names why, with nothing written: when it is
in Backlog, `F-0001 is in Backlog: start it first`; blocked already, `F-0001
is blocked already`; or completed, `F-0001 is completed already`; when the
reason or what it waits on is blank; when the record does not hold the
Feature; and in the worktree of a work item, whose branch writes that work
item alone. An unblock exits 2 when the Feature is not blocked, `F-0001 is
not blocked`, or the record does not hold it. A blocked Feature is not
started once more: `fgraph start F-0001` exits 2, `F-0001 is blocked: unblock
it first`.

### fgraph unblock

`fgraph unblock` puts a blocked work item, Task or Feature back to work. A blocked Task or Feature is unblocked once it can go on. It is started again, with the started time it
had, and can be completed or blocked once more:

```sh
fgraph unblock T-0001
# unblocked T-0001 of S-0001
```

An unblock exits 2 and names why when the Task is not blocked, when the text
is no id, or when the record does not hold the Task. With the development on,
run on `main` for a Task of a started Story that has a worktree, it names
that worktree: `S-0001 is started: its Tasks are written in its worktree, <path>`.

A blocked Task or Feature is unblocked once it can go on. It is started again, with the started time it
had, and its block leaves its file. When no work item of it is started, the
unblock starts the next one, as the completion of one does:

```sh
fgraph unblock F-0001
# unblocked F-0001
# started S-0003
```

The two are one commit of the record, `fgraph: unblock F-0001 and start S-0003
in the record`, and with the development on S-0003 gets its branch and its
worktree at that commit, named on a third line as after a landing. While a
work item of the Feature is started or blocked the unblock starts none: it
says `unblocked F-0001` alone and its commit is `fgraph: unblock F-0001 in the
record`. A next work item that cannot start stays in Backlog and the unblock
stands: the line after it says `not started:` and why, as after a completion
(under fgraph complete), and `fgraph start S-0003` starts it once what refused it is gone.

### fgraph complete

`fgraph complete` completes a Task with the commit that holds its work, or a work item once its Tasks are completed. Complete each Task with the commit that holds its work, then the Story with
the commit on `main` that holds it. `--commit` is a sha of 7 to 40 hex digits;
with the development on `fgraph` looks it up in git, and with it off it is kept
as given. With the development on that commit holds only files the Task names:

```sh
fgraph complete T-0001 --commit 3e9ae5c
# completed T-0001 of S-0001 at 3e9ae5c

fgraph complete S-0001 --commit 677f9b0
# completed S-0001 at 677f9b0

fgraph status
# Backlog (0)
# In Progress (0/3)
# Completed (1)
#   S-0001  677f9b0  Raise the Stories fgraph lists under Backlog from 0 to 1
```

`fgraph show` names the commit of the Story and of each completed Task. A
complete exits 2 and names why when the item is still in Backlog, when a
Story has Tasks not completed, when the item is completed already, when the
commit is no sha, or, with the development on, when the repository does not hold
the commit or, for a Task, when the commit changed a file its brief does not
name. A completed Story takes no new Task.

With the development on, `fgraph complete S-0001` on `main` of a started Story or Bug whose
Tasks are completed in its worktree, while the copy of `main` still holds a Task to complete,
exits 2 and writes nothing: `fgraph: error: S-0001 has its Tasks completed in its worktree:
fgraph land S-0001 completes it`. With a Task not completed in its worktree it prints
`S-0001 has Tasks to complete first: T-0001`, naming the Tasks not completed there. An item
whose branch was merged by hand, its Tasks completed on `main`, is completed as before.
`fgraph land` completes such an item.

The commit is the evidence of the development: the work beside the record
that the item is completed with. So `fgraph complete` needs `--commit` with
the development on, of a Task as of a Story, and without it exits 2 naming
the option and the key:

```sh
fgraph complete T-0001
# fgraph: error: T-0001 is completed with --commit: the development is on, development.enabled = true

fgraph complete T-0001 --commit c6e0f15
# fgraph: error: T-0001 cannot complete: the repository holds no commit c6e0f15
```

With the development off there is no such work to name, and `fgraph complete`
takes no commit, of a Task as of a Story. The item is completed without one:
`fgraph status` lists the Story under Completed with its id and its title
alone, and `fgraph show` lists no commit line of it nor of its Task:

```sh
fgraph complete T-0001
# completed T-0001 of S-0001

fgraph complete S-0001
# completed S-0001

fgraph status
# Backlog (0)
# In Progress (0/3)
# Completed (1)
#   S-0001  Raise the Stories fgraph lists under Backlog from 0 to 1

fgraph show S-0001
# S-0001  Raise the Stories fgraph lists under Backlog from 0 to 1
#   bucket       completed
#   given        a record with no items
#   when         a Story is added
#   then         fgraph status lists it under Backlog
# Tasks (1)
#   T-0001  Add the show command to src/flowgraph/cli.py, listing a Story
#     bucket           completed
#     expected output  changed: src/flowgraph/cli.py gains the show command
```

A `--commit` given with the development off is still kept as the evidence, not
looked up, and status and show list it. The file of an item completed without a commit
holds no `commit` key.

A `fgraph complete` at a sha whose brief names a file is refused, exit 2, when the commit
changes none of the files its brief names: a sha of an older commit or of the record alone, as
`T-0001 cannot complete: the commit SHA changes none of the files its brief names; its brief reads as paths: WORDS` (B-0135, B-0183), WORDS being each word read as a path, sorted and joined by `, `; a
brief that names no file is not judged.

The complete of a Task also reads the files its commit changed and refuses one
the title, the output and the description of the Task do not name, by its path
from the top of the repository or by a directory of two segments or more with a trailing slash (src/flowgraph/ names its files, src/ names none), a line
number or a test name after a colon cut, so `src/a.py:12` names `src/a.py`; a word holding `*`, `?` or `[` is a glob that names a kind of
file, never one file, so it names none (`test_*.py` names no file, B-0171); each text
is read up to the words `Out of bounds:` alone, so what a Task puts out of bounds after them
names no file (B-0053), and `fgraph commit` and `fgraph brief --not-named` read the same.
The words `Read only:` end a text the same way, for a file a Task cites and does not
change: a start beside a work item that changes it is not refused, and a commit that
changes it is (B-0195). A file the commit renamed counts by its old path and by its new one,
so a rename of a file the brief names by its new path alone is refused for the old (B-0222). The
files of the record are never asked; with the development off nothing is asked:

```sh
fgraph complete T-0001 --commit 3e9ae5c
# fgraph: error: T-0001 cannot complete: the commit 3e9ae5c changed what its brief does not name: docs/notes.md
```

A Risk with no Task is closed by `fgraph complete R-0001 --decision TEXT --answer WORD` (S-0319),
the flags a Spike takes, with the answer `resolved` (its cause is gone), `mitigated` (what handles
it is on `main`), `accepted` (it is kept as it is, the reason in the decision) or `occurred` (it
happened, and a Bug or a Story filed during it is the work that follows):

```sh
fgraph complete R-0001 --decision "the host retries the push" --answer accepted
# completed R-0001

fgraph status
# Backlog (0)
# In Progress (0/3)
# Completed (1)
#   R-0001  accepted  The push of main is refused by the host
```

The Risk goes from Backlog to Completed and is never started: its file holds no `started` time
and no commit, and `fgraph status --times` lists no flow for it. `--commit` is refused with exit 2
(`R-0001 is completed with no commit: a Risk with no Task has no work`), with the development on
as off. The decision is kept as a knowledge line, `R-0001#1  the host retries the push (answer
accepted)`, listed by `fgraph knowledge`; the line of an accepted Risk alone is standing, so
`fgraph knowledge --mark standing` lists it, and that of `resolved` or `mitigated` is a plain decision with no mark,
as the Risk rules nothing after it. `--about` and `--governs` give it its terms and files as for a
Spike, and a later line supersedes it as it does any line, `fgraph note R-0001 --decision TEXT
--supersedes R-0001#1`. `mitigated` is taken once an item the Risk depends on is completed, one of
several is enough, and a removed one is none: with none completed it exits 2 and the Risk stays
open, `R-0001 is completed as mitigated once an item it depends on is completed: S-0001 is
backlog`, or `it depends on none, amend it with --depends-on ID`. No answer and no decision exits 2 with
`R-0001 is completed with its decision: it states a trigger and an impact`; an answer with no
decision exits 2 with `an answer is given beside its decision`; a decision with no answer, or with
another word, exits 2 with `R-0001 is completed with its answer: resolved, mitigated, accepted or
occurred`. `occurred` is
taken once a Bug or a Story is filed during the Risk, `fgraph add bug ... --filed-during R-0001`
(S-0321): the Risk is listed as completed with the answer `occurred` and that item stays in
Backlog. A Spike, an Upkeep or a Risk filed during it is none, and a Bug or a Story removed
counts for nothing, as a removed item does for `mitigated`; with none left it exits 2, writes
nothing and the Risk stays open, `R-0001 is completed as occurred once a Bug or a Story is filed
during it: none is, file it with --filed-during R-0001`. Its decision is a plain line, as that of
`resolved`: no mark, and `fgraph knowledge --mark standing` does not list it. A Risk that holds
Tasks is closed by `fgraph complete R-0001 --decision TEXT --answer WORD` with `resolved`,
`accepted` or `occurred` (S-0327), a started one and one in Backlog alike: each Task neither
completed nor removed is removed with the reason `R-0001 is closed as ANSWER`, the completed ones
stay completed, the decision is kept with its answer, and main takes the write of the record
alone, nothing of the branch merged. With a decision and no answer, or another word, `fgraph
complete` of it exits 2 with `R-0001 is completed with its answer: resolved, mitigated, accepted or
occurred`. A started Risk is read where its Tasks are written, in its worktree. With the development
on its worktree and its branch are then dropped, and the command
prints `dropped branch BRANCH at SHA: git branch BRANCH SHA makes it again`, the short sha of the
last commit of the branch, from which it can be made again; a step git refuses after the write
leaves the Risk closed and the branch kept, exit 2, with the error of git followed by
`R-0001 is closed, its branch BRANCH is kept at SHA`. Before any write the close is refused,
exit 2 and nothing changed, while the worktree holds a change not committed
(`R-0001 cannot be closed: the worktree of BRANCH holds changes not committed: FILE`) or the branch
has no worktree (`BRANCH has no worktree`); a Risk whose worktree and branch are both gone is
closed from the copy of main, and a blocked one is refused as blocked until it is unblocked. With
the development off the Tasks are read on main and no branch is asked of git. A `--commit` is
refused, the close having none, and the close starts no work item, a Feature's next one included.
The counterpart of the Risk in the tracker is Done after it. The tool complete of `fgraph mcp`
gives `resolved` and `occurred` to this command and still refuses `accepted`. The answer
`mitigated` is refused of a Risk that holds Tasks as before, exit 2 and nothing written:
`R-0001 holds Tasks: only a Risk with no Task is completed from Backlog` in Backlog,
`R-0001 has Tasks to complete first: T-0001` started, the Tasks of a started Risk read in its
worktree, not in the copy of main. Any `fgraph complete` of a Risk is refused for the state of the
Risk before a commit is asked, with the development on: `R-0001 is completed already`,
`R-0001 is removed already` and `R-0001 is blocked: unblock it first`. `fgraph status
--format json` lists the Risk in the bucket `completed` with its `answer`, `kind` `risk` and
`commit` and `flow` null; the board lists it as `R-0001  accepted  title`. `fgraph show R-0001`
prints `answer` beside its trigger and impact and no Done block, its JSON holding `done` null: a
Risk completed with no commit has no work to merge, to test, to tag or to install. A file of a
Risk held with another answer, `done` for one, is refused by `fgraph show R-0001`, exit 2, with
`FILE holds no Risk: the answer done is none of resolved, mitigated, accepted or occurred`.
The close of a Risk starts no work item of its Feature: the next one in Backlog stays there.

The completion of a work item of a started Feature starts the next one, in
the same write, beside those of the Feature still started. The next one is
the first of its work items in Backlog in the order they start in, the one
`fgraph reorder` gives them (under fgraph reorder). Here F-0001 holds S-0001, started, and
S-0003, a second Story under it, in Backlog:

```sh
fgraph complete S-0001 --commit 677f9b0
# completed S-0001 at 677f9b0
# started S-0003

fgraph status
# Backlog (1)
#   S-0002  []  Raise the kinds of work item fgraph adds from 1 to 2
# In Progress (1/3)
#   F-0001  1/2 W  Raise the kinds of work a project tracks with fgraph from 1 to 5
#     S-0003  0/1 T  0d  Raise the Stories fgraph lists under Completed from 0 to 1
#     S-0001  1/1 T  Raise the Stories fgraph lists under Backlog from 0 to 1
# Completed (0)
```

The start is named on a line of its own after the completion, and the two
are one commit of the record, `fgraph: complete S-0001 and start S-0003 in the
record`. The next work item is started as `fgraph start S-0003` starts it:
with the development on it gets its branch, named by the slug of its title,
checked out in a worktree of its own at that commit of the record. The
completion is then a landing, which names the branch once the worktree and
the branch it landed are removed; `fgraph complete` on main, after a merge
made by hand, branches the next one the same way:

```sh
fgraph land S-0001 --message "feat: land the Stories listed under Backlog"
# landed S-0001 at 3e9ae5c
# run: a Story is added -> fgraph status lists it under Backlog
# started S-0003
# branch wi/S-0003-raise-the-stories-fgraph in /src/project.worktrees/S-0003-raise-the-stories-fgraph
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
```

A next work item that cannot start stays in Backlog, and the completion
stands: it exits 0, is committed as a completion alone, `fgraph: complete
S-0001 in the record`, and names why on the line after it, as `not started:`
and the refusal of that start:

- when it has no Task: `not started: S-0003 has no Task to start with`;
- with `development.driver` set to `agent`, when it has no complexity:
  `not started: S-0003 has no complexity to start with: set it with fgraph amend S-0003 --complexity low, medium or high`;
- when `[development] parallel` refuses one more started work item:
  `not started: S-0003 cannot start: development.parallel = 1, started already: S-0002`;
- when its title gives no slug to name its branch.

`fgraph start S-0003`, on main, starts it once what refused it is gone. A
completion starts nothing when no work item of the Feature is left in
Backlog -- the last one completes the Feature, next -- and nothing under a
Feature that was never started.

The alternative, that the developer starts each work item of a Feature with
`fgraph start`, was shown with the plan of S-0053 and not taken: by the
developer's words of 2026-11-21 the Feature starts its work items.

A Feature moves to Completed with its last work item: the completion that
leaves each work item of a started Feature completed or removed completes the
Feature in the same write. Here S-0001 is the one work item of F-0001:

```sh
fgraph complete S-0001 --commit 677f9b0
# completed S-0001 at 677f9b0
# completed F-0001 at 677f9b0

fgraph status
# Backlog (1)
#   S-0002  []  Raise the kinds of work item fgraph adds from 1 to 2
# In Progress (0/3)
# Completed (1)
#   F-0001  677f9b0  Raise the kinds of work a project tracks with fgraph from 1 to 5

fgraph show F-0001
# F-0001  Raise the kinds of work a project tracks with fgraph from 1 to 5
#   bucket       completed
#   commit       677f9b0
# Criteria (2)
#   a developer sees every work item of the project by bucket
#   a developer adds every kind of work
# Work items (1)
#   S-0001  Raise the Stories fgraph lists under Backlog from 0 to 1  completed
```

The Feature holds the commit of that completion as its evidence, and none
when the work item is completed without one, as with the development off:
`completed S-0001`, then `completed F-0001`, and the line of the Feature is
`F-0001  677f9b0  <title>`. The line of a completed Feature is its id, its
commit and its title, with no count of its work items: the commit stands right
after the id, as the commit of a completed work item stands before its title.
It is placed under Completed by its completed
time, and its completed work items stay within it: counted in its progress,
listed by `fgraph show F-0001`, on no line of `fgraph status`. The Feature
and the work item are completed in one commit of the record, `fgraph: complete
S-0001 and F-0001 in the record`.

Only a completion completes a Feature. A completion that leaves a work item
of it in Backlog leaves the Feature started, and starts that work item
(above). `fgraph remove` of its last work item in Backlog leaves the Feature
started too: that Feature stays under InProgress, `F-0001  1/1 W  <title>`. A
removed work item holds nothing back and is counted in neither number.
`fgraph complete F-0001` then completes it, now, at the commit of its last
completed work item, none when none is, committed as `fgraph: complete F-0001
in the record`. `fgraph remove F-0001` is the way out of a started or blocked Feature
whose criteria were not met (under fgraph remove), as `fgraph complete F-0001` is of one whose were:

```sh
fgraph complete F-0001
# completed F-0001 at 677f9b0
```

It exits 2 with nothing written while a work item of the Feature is neither
completed nor removed, naming it, for a Feature in Backlog, completed or
removed, and when given `--commit`:

```sh
fgraph complete F-0001
# fgraph: error: F-0001 cannot complete: S-0002 is in Backlog

fgraph complete F-0001 --commit 677f9b0
# fgraph: error: F-0001 takes no --commit: it is completed at the commit of its last completed work item
```

### fgraph land

`fgraph land` lands a work item on `main` in one step, and merges the branch, or with a pull request waits for the host to, gates it, and pushes and tags when the record says so. In a git repository whose record has the development on, `fgraph land` does
the landing in one step, run in the checkout of `main` once every Task of the
Story is completed on its branch. The message of the merge commit is yours:

```sh
fgraph land S-0001 --message "feat: land the Stories listed under Backlog"
# landed S-0001 at 677f9b0
# run: a Story is added -> fgraph status lists it under Backlog
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
```

The lines after the first name the criterion of the Story, to run on `main` at
the commit named above it: a Story stated as one Then prints its When and its
Then, as `run: <when> -> <then>`; a Story stated in invariants prints one line
per invariant, `run: <when> -> <invariant>`, and a Story stated in cases one line per case,
`run: <when> with <input> -> <output>`. `fgraph verify S-0001 --yes` or
`fgraph verify S-0001 --no` keeps the answer. A Bug prints its expected alone,
as `run: <expected>`; a Spike lands with its answer, and a Risk with its answer mitigated, and
print no such line; a
part written over several lines is printed on one.

After the `run:` lines a landing prints one line,
`governed: <ref> governs <paths>, keep it or replace it: <first sentence>`, for each
standing decision that governs a file the branch changed, <paths> being the paths it governs
that the branch changed, separated by commas, the first five and then `and <n> more`; each path
is as the decision holds it, a folder named as the folder, once; the decisions noted on the landed work item and those a line
supersedes are left out. A file the branch renamed counts by its old path and by its new one,
so a decision that governs the old path is named too. Keep the decision or replace it with a
new one; the landing is made either way.

With the development on, `fgraph land` of the last work item completes the
Feature the same way, at the commit the landing leaves main on:

```sh
fgraph land S-0001 --message "feat: land the Stories listed under Backlog"
# landed S-0001 at 3e9ae5c
# run: a Story is added -> fgraph status lists it under Backlog
# completed F-0001 at 3e9ae5c
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
```

The Feature is written on main, as the landing is. A work item completes on
main alone, as it starts there, so the next work item its completion starts
is started on main too: `fgraph complete S-0001` in its worktree, or on any
branch but main, exits 2 with nothing written, naming the work tree on main,
and its landing completes it. A Task completes anywhere:

```sh
fgraph complete S-0001 --commit 677f9b0
# fgraph: error: S-0001 completes on main, in /src/project: /src/project.worktrees/S-0001-raise-the-stories-fgraph is on wi/S-0001-raise-the-stories-fgraph
```

A landing reads the Feature of its work item with its other checks, while the
merge is held: a Feature the record does not hold refuses the landing before
`main` moves.

#### fgraph land merge

`fgraph land merge` sets how a landing merges the branch of a work item into `main`, by merge-commit, squash, fast-forward or pull-request. The development says how a landing merges when the record names a way:

```toml
[development]
enabled = true
merge = "squash"
```

`merge` is one of four words. Each is a way `fgraph land` puts the work of
the branch on `main`:

| `merge`                     | `main` gains                                               | `--message`                 |
| --------------------------- | ---------------------------------------------------------- | --------------------------- |
| `merge-commit`, the default | one merge commit of the branch, with two parents           | needed: it words the commit |
| `squash`                    | one commit of its own that holds the work, with one parent | needed: it words the commit |
| `fast-forward`              | no new commit: `main` moves to the tip of the branch       | refused: no commit to word  |
| `pull-request`              | nothing from fgraph: its pull request merges the branch    | refused: no commit to word  |

Left out, the key is `merge-commit`, the one merge a landing made before the
key. Whatever the way, the Story is completed at the commit `main` is then
on, the record is committed, and the worktree and the branch are removed, as
shown under fgraph land. A landing by `fast-forward` exits 2,
with nothing merged, when `main` holds a commit the branch lacks. It is a key
of the development, so it says nothing with the development off. Any other
word exits 2 naming the key, whatever the command:

```sh
fgraph status
# fgraph: error: /src/project/.fgraph/config.toml: development.merge is "rebase": it takes merge-commit, squash, fast-forward or pull-request
```

It merges the branch `wi/S-0001-*` into `main` as one merge commit under
that message, completes the Story at that commit, commits the record as
`fgraph: complete S-0001 in the record`, and removes the worktree and the
branch. A land exits 2 and names why, with nothing merged, when the
development is off, when a Task of the Story is not completed, when the
checkout it runs in is not on `main`, when `delivery.push` is `true` and
`main` tracks no branch of a remote, when the Story is completed or removed
already, said as `S-0001 is completed already` or `S-0001 is removed already`
before its branch is looked for, so a branch gone or kept changes nothing of it,
when the Story has no branch or several, when the record is outside a git work
tree, when git refuses the merge, or when the gate of the record fails.

A land is refused too, before the merge and with nothing merged, while the
checkout of `main` holds a file changed and not committed: a tracked file
changed, staged or not, and a new file git does not ignore, never a file of the
record. It exits 2 and names each file; the file is left as it is:

```sh
fgraph land S-0001 --message "feat: land the Stories listed under Backlog"
# fgraph: error: S-0001 cannot land: the checkout of main holds changes not committed: other.txt -- nothing is merged; commit each or take it back
```

That is a landing by `merge-commit`, the way of a record whose `config.toml`
names no `[development] merge`. With `merge = "squash"` the same command puts
the work of the branch on `main` as one commit of its own under the message,
with one parent: `main` holds none of the commits of the branch, and the
Story is completed at that one commit. With `merge = "fast-forward"` `main`
moves to the tip of the branch and no commit is made, so the landing takes no
message, and the Story is completed at the tip:

```sh
fgraph land S-0001
# landed S-0001 at 2c41d07
# run: a Story is added -> fgraph status lists it under Backlog
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
```

The message goes with the commit a landing makes. A landing by `merge-commit`
or `squash` exits 2 without `--message`, and one by `fast-forward` or
`pull-request` exits 2 with it, each naming the key:

```sh
fgraph land S-0001
# fgraph: error: S-0001 cannot land without --message: development.merge = squash makes a commit to word

fgraph land S-0001 --message "feat: land the Stories listed under Backlog"
# fgraph: error: S-0001 cannot land with --message: development.merge = fast-forward makes no commit to word
```

A fast-forward needs a branch that holds every commit of `main`. When `main`
holds a commit the branch lacks, the landing exits 2 with nothing merged:

```sh
fgraph land S-0001
# fgraph: error: S-0001 cannot land by fast-forward: main holds a commit wi/S-0001-raise-the-stories-fgraph lacks -- rebase wi/S-0001-raise-the-stories-fgraph on main or merge main into it
```

A landing merges into a checkout of `main` that holds no merge of its own. One
you left unconcluded there is named and left as it was, and a branch that
brings no commit `main` lacks, merged by hand or by a landing that stopped
after its merge, is taken up at the commit `main` is on: no commit is made, so
nothing you staged is taken into the commit of a landing:

```sh
fgraph land S-0001 --message "feat: land the Stories listed under Backlog"
# fgraph: error: a merge is held in /src/project: commit it or abort it first
```

#### fgraph land gate

`fgraph land gate` runs the command the record names on a work item before it lands, and stops the landing when it fails. The development gates a landing when the record names a command:

```toml
[development]
enabled = true
gate = "make check"
```

`gate` is one command of the record, a command line run at a landing. It is
the reading, decided when S-0042 was ordered, of the developer's words of
2026-11-21 on starting a work item, "checks if criteria are met before
closing": the gate is apart from the check of a Task, which the complete of that
Task runs, and the Given / When / Then of the Story is neither run nor
confirmed by it. `fgraph land` runs the gate
through the shell at the top of the work tree of `main`, once the work of the
branch is merged there and before the landing is committed or the Story
completed, so the gate checks the tree `main` will have. Its output is
written as the gate writes it. A gate that exits with another status than 0
leaves `main` where it was, whatever the `merge`, and the landing exits 2
naming the command and its status:

```sh
fgraph land S-0001 --message "feat: land the Stories listed under Backlog"
# fgraph: error: S-0001 cannot land: development.gate = "make check" exited with status 2
```

With no gate set, a landing is refused instead, nothing merged, when the
branch lacks a commit of `main` that changed a file outside the record; a gate
set checks the merge held in its place:

```sh
fgraph land S-0002 --message "feat: land another Story"
# fgraph: error: S-0002 cannot land: its branch lacks what main changed since outside the record: run fgraph sync in <its worktree> first
```

A landing run again once `main` holds the branch already, it is never refused
for what `main` changed outside the record (B-0163), as after the host merged a
pull request. Nothing is merged then: the Story stays started, with its branch and its
worktree, to be fixed there and landed again. A gate that passes lands as the
landing is shown under fgraph land. The Tasks completed stay the first rule of a
landing: a Story with a Task to complete is refused for it, and its gate is
not run. The key has no default: left out, a landing runs no gate, and a
landing that completes its work item says so with one line on the error output,
`fgraph: warning: nothing was checked: gate: off -- fgraph config set
development.gate COMMAND`, before any error line of the run, its exit status
and standard output as with a gate. A pull request opened or still open and a
refusal say no such line. It is a
key of the development, so it gates nothing with the development off. An
empty command line exits 2 naming the key, whatever the command:

```sh
fgraph status
# fgraph: error: /src/project/.fgraph/config.toml: development.gate is "": it takes a command line
```

A record whose `config.toml` names a `[development] gate` runs that command
at every landing, by each way, between the merge and the commit. The gate
runs in the checkout of `main` with the work of the branch merged in, not yet
committed; a landing by `fast-forward` runs it on that same merge before
`main` moves to the tip. When the gate fails the landing exits 2 naming the
command and its status, as shown with the configuration, and the merge is
dropped: `main` is where it was. Ctrl-C during the gate drops it as well.

A gate checks the tree; it is not meant to change it. A file the merge brought
that the gate changes goes with the merge when it is dropped, and is left
changed in the checkout when the gate passes, as the commit of a landing holds
what the merge staged alone. A file the gate writes or changes outside the
merge -- a report, a cache, a build -- stays in the checkout, uncommitted,
whatever the gate exits with. Unless git ignores it, a file the gate leaves
changed or new there refuses the next landing until it is committed or taken
back.

#### fgraph land push

`fgraph land push` pushes `main` to its remote after a landing. The delivery pushes a landing to the remote of `main` when the record says so:

```toml
[development]
enabled = true

[delivery]
push = true
```

`push` is `true` or `false`, `false` by default, so a record that names none
pushes nothing, as a landing did before the key. With it `true`, `fgraph
land` pushes `main` to the branch it tracks on its remote right after the
merge and before the write that completes the Story, and again as its last
step, to carry that write: after the removal of its worktree and its branch,
and the branch of the next work item of a Feature. The landing names the
remote once, on a line of its own (where `delivery.main` is `pull-request`,
below, neither push is made and the record is carried by a record-pull-request):

```sh
fgraph land S-0001 --message "feat: land the Stories listed under Backlog"
# landed S-0001 at 3e9ae5c
# run: a Story is added -> fgraph status lists it under Backlog
# pushed main to origin
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
```

With `push` `true`, a `main` that tracks no branch of a remote is refused
before the merge, exit 2, with nothing merged, the Story started and its
branch and worktree as they were. Give `main` an upstream, `git push
--set-upstream origin main`, or turn the push off:

```sh
fgraph land S-0001 --message "feat: land the Stories listed under Backlog"
# fgraph: error: S-0001 cannot land: main tracks no branch of a remote to push to -- run git push --set-upstream <remote> main, or fgraph config set delivery.push false
```

A push git refuses -- a remote it cannot reach -- before the write that
completes leaves the Story started and merged: `main` holds the merge, nothing
is undone, since history only moves forward, and its branch and worktree stay.
The landing exits 2 naming the git command and its error, then that `main` is
not pushed and the Story merged and not completed. Run `fgraph land` again
once the remote is there: it takes the landing up at the commit `main` is on,
pushes and completes the Story:

```sh
fgraph land S-0001 --message "feat: land the Stories listed under Backlog"
# fgraph: error: git push --quiet origin refs/heads/main:refs/heads/main failed: fatal: Could not read from remote repository. -- main is not pushed -- S-0001 is merged at 3e9ae5c and not completed -- run fgraph land S-0001 again
```

A push of `main` that the remote refuses for its policy -- the remote takes
changes of `main` by pull request alone -- ends on a line of its own that names
the case and the keys that answer it. The Story stays merged and not completed,
as above:

```sh
fgraph land S-0001 --message "feat: land the Stories listed under Backlog"
# fgraph: error: git push --quiet origin refs/heads/main:refs/heads/main failed: remote: TF402455: Pushes to this branch require a pull request. -- main is not pushed -- S-0001 is merged at 3e9ae5c and not completed -- run fgraph land S-0001 again
# origin takes changes of main by pull request alone: set delivery.main = "pull-request", development.merge = "pull-request" and tracker.name with fgraph config set, then run fgraph land S-0001 again
```

What to run next depends on how `development.merge` merged the Story.

Where it is `pull-request`, `main` holds commits of the record alone. Set the
three keys, then run `fgraph land S-0001` again: it takes the landing up where
it stopped.

Where it merged on `main` itself, as above, the merge is on the local `main`
and changes files outside the record. The record cannot carry it, so the rerun
under the keys is refused, nothing merged and nothing pushed:

```sh
fgraph land S-0001
# fgraph: error: S-0001 cannot land, nothing is merged: fgraph record push carries the commits of the record alone: 9233263 feat: do the work of the Task changes work.txt -- nothing is pushed and no record-pull-request is opened
```

Bring that merge to the remote by a pull request of your own. Once it is
merged, run `fgraph land S-0001` again. It completes the Story and carries the
record to `main` by a record-pull-request:

```sh
fgraph land S-0001
# landed S-0001 at 2541b05
# run: an action -> another
# carried 1 commit of the record to main by its record-pull-request https://dev.azure.com/org/Proj/_git/project/pullrequest/1 at 57099a8
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
```

If the Story has no counterpart in the tracker, the rerun stops before the
carry: it exits 2 with `S-0001 cannot land through a pull request: it has no
counterpart in the tracker -- run fgraph tracker push first`.

The last push, once the Story is completed, refused leaves the landing whole,
with the push left to you: the lines of the landing stay on the output, and it
exits 2 with the error ending `-- S-0001 is landed at 3e9ae5c, main is not
pushed -- run git push origin refs/heads/main:refs/heads/main`, the command
that pushes `main` to the branch it tracks:

```sh
fgraph land S-0001 --message "feat: land the Stories listed under Backlog"
# landed S-0001 at 3e9ae5c
# run: an action -> another
# pushed main to origin
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
# fgraph: error: git push --quiet origin refs/heads/main:refs/heads/main failed: fatal: Could not read from remote repository. -- S-0001 is landed at 3e9ae5c, main is not pushed -- run git push origin refs/heads/main:refs/heads/main
```

When the remote refuses that last push for its policy, the status is 2 as well,
and the error ends on a line of its own that names the case and the key, then
`fgraph record push`, in place of the git
command -- a pull request carries the record, so the push is not repeated by hand:

```sh
fgraph land S-0001 --message "feat: land the Stories listed under Backlog"
# landed S-0001 at 3e9ae5c
# pushed main to origin
# installed: make install passed
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
# fgraph: error: git push --quiet origin refs/heads/main:refs/heads/main failed: remote: TF402455: Pushes to this branch require a pull request. -- S-0001 is landed at 3e9ae5c, main is not pushed
# origin takes changes of main by pull request alone: set delivery.main = "pull-request", development.merge = "pull-request" and tracker.name with fgraph config set, then run fgraph record push
```

It is a step of a landing, so it pushes nothing with the development off,
where it is held as written and the landing is refused as above.

#### fgraph land pull-request

`fgraph land pull-request` leaves the landing to a pull request on the host of the remote, so fgraph merges nothing into `main` itself, and under `approver = "agent"` with a tracker it approves and completes that pull request. With `merge = "pull-request"` the landing is left to a pull request on the
host of the remote. The first run checks the merge as any way does -- the
Tasks completed, the gate -- drops it, pushes the branch to the remote `main`
tracks and names the command that opens its pull request: nothing is merged,
written or removed.
A landing run again once `main`
holds the branch already, it is never refused for what `main` changed outside the
record (B-0163). With no tracker named, fgraph opens no pull request and
fetches nothing. Once
the pull request is merged and `main` pulled, the same command completes the
Story at the commit `main` is on and removes the worktree and the branch:

```sh
fgraph land S-0001
# pushed wi/S-0001-raise-the-stories-fgraph to origin
# open its pull request: gh pr create --base main --head wi/S-0001-raise-the-stories-fgraph
# S-0001 is not completed: run fgraph land S-0001 again once main holds its pull request merged

git pull --ff-only origin main
fgraph land S-0001
# landed S-0001 at 3e9ae5c
# run: a Story is added -> fgraph status lists it under Backlog
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
```

With the tracker named (`[tracker] name = "azure-devops"`) and the work item
pushed to it, the first run opens the pull request in the repository of Azure
DevOps the remote of `main` is (its url read from git), needing `tracker.organization`,
`tracker.project` and the token file alone, from the branch to
`main`, titled with the id and the title of the work item and linked to its
counterpart. It is never set to complete itself, nor to move the counterpart
at its merge, since fgraph moves it. The counterpart, the token and the
repository are read before the branch is pushed, so a refusal of any of them
pushes nothing:

```sh
fgraph land S-0001
# pushed wi/S-0001-raise-the-stories-fgraph to origin
# opened its pull request: https://dev.azure.com/org/Proj/_git/project/pullrequest/1
# S-0001 is not completed: it waits for the merge of its pull request -- run fgraph land S-0001 again once it is merged
```

Each run reads the latest pull request of the branch first, before anything
is merged. Run again while it is open, the landing opens no second one, holds
no merge, pushes nothing and exits 0 with the work item in progress:

```sh
fgraph land S-0001
# its pull request https://dev.azure.com/org/Proj/_git/project/pullrequest/1 is open: S-0001 waits for its merge
```

A pull request abandoned in the tracker is never replaced by a new one: the
landing exits 2 naming it, with nothing merged, pushed or written, and the
work item stays in progress until it is reactivated there:

```sh
fgraph land S-0001
# fgraph: error: S-0001 cannot land: its pull request https://dev.azure.com/org/Proj/_git/project/pullrequest/1 is abandoned -- reactivate it and run fgraph land S-0001 again
```

Run once the pull request is merged in the tracker, the landing fetches
`main` from the remote it tracks and merges the remote `main` into it, a
fast-forward when it can be one, checks the work item completes, then completes
it at the short sha of the merge commit of the pull request, removes the
worktree and the branch, and steps the counterpart to the completed state. No
gate runs then, since the merge is made. A `main` that holds a commit its
remote lacks is merged, not refused; a conflict of that merge exits 2 naming
the git command, `main` as it was. A `main` that, caught up, does not hold the
merge commit exits 2 naming it:

```sh
fgraph land S-0001
# landed S-0001 at 5d1c0b2
# run: a Story is added -> fgraph status lists it under Backlog
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
```

A record whose `config.toml` names `[development] approver = "developer"` holds
every landing for the developer: the landing waits, nothing is merged, and the
command says why. The tool land of fgraph mcp is refused the same, with the same
line, since no tool takes `--approved`. The developer approves it by the same command with
`--approved`, which is the word of the developer and is kept in no record:

```sh
fgraph config set development.approver developer

fgraph land S-0001 --message "feat: land the first Story"
# fgraph: error: S-0001 cannot land: development.approver = developer, the landing waits for the developer -- run fgraph land S-0001 --approved once the developer approves it

fgraph land S-0001 --message "feat: land the first Story" --approved
# landed S-0001 at 3e9ae5c
# run: a Story is added -> fgraph status lists it under Backlog
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
```

Under `[development] merge = "pull-request"` with the tracker named
(`[tracker] name`), the merge of the pull request in the tracker is the approval
of the developer: the landing is not held and needs no `--approved`, since it
opens the pull request and completes the work item only once it is merged.
Every other combination under `approver = "developer"` is held as above.

Under `approver = "agent"` with the tracker named, one `fgraph land` opens the
pull request, approves it as the owner of the token, completes it, reads it
again as merged and completes the work item at its merge commit, with no hand
step:

```sh
fgraph land S-0001
# pushed wi/S-0001-raise-the-stories-fgraph to origin
# opened its pull request: https://dev.azure.com/org/Proj/_git/project/pullrequest/1
# approved its pull request
# completed its pull request
# landed S-0001 at 5d1c0b2
# run: a Story is added -> fgraph status lists it under Backlog
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
```

Where a policy of the repository refuses the vote or the completion (a status
400, 403 or 409), the landing says which, leaves the pull request open, exit 0
with the work item in progress, and says what it waits for. A required build
that is queued or running, or not listed yet, is waited for as `fgraph record
push` waits: the completion is asked again and the pull request read every 10 s
for at most 30 reads and 300 s, and the landing completes the pull request and
lands in the same run, printing `completed its pull request` once its own ask
took the completion; past the bound it prints `ID is not completed: the build
the repository requires of its pull request has not succeeded yet -- run
fgraph land ID again once it has succeeded`. A build that failed, a review the
repository requires and any other policy are said at once, with no wait, each
ending on the condition after which `fgraph land ID` completes the pull request;
a build that fails during the wait ends it at once. A run cut short in the wait
is taken up by the next one, which opens no second pull request. Under approver
developer nothing changes. A
completion the tracker queues merges a few seconds later, so after a completion
the landing re-reads the pull request each second until it is merged, for at
most 10 s and 10 reads, and lands at the merge commit; a completion not yet
merged after those re-reads says so and waits too:

```sh
# its approval was refused by a policy of the repository: MESSAGE
# its completion was refused by a policy of the repository: MESSAGE
# its completion is not yet merged: the pull request URL is open
```

A token the tracker refuses at either call exits 2 naming the key.

Run again while its pull request is still open, under `approver = "agent"` the
landing runs the gate, pushes nothing, opens no second pull request, approves
it, completes it and lands as above, so a refused vote or a completion not yet
merged never leaves it waiting for good; a gate that fails asks for neither and
leaves the pull request open. Under `approver = "developer"` it only says it
waits.

Every other rule of a landing holds for each way: what it refuses, that
nothing is merged then, and the commit of the record after it.

Under `pull-request` `fgraph land` is refused before anything is merged, exit 2,
with nothing merged or pushed: where `development.merge` is another word than
`pull-request`, since a merge made on `main` puts there a commit outside the
record that no record-pull-request carries; where no tracker is set; and, under
`delivery.push = true`, where `main` holds beyond its remote a commit that changes
a file outside the record, named as `fgraph record push` names it:

```sh
fgraph land S-0001
# fgraph: error: S-0001 cannot land: delivery.main = "pull-request" brings the record alone to main by a pull request, and development.merge = "squash" merges on main -- run fgraph config set development.merge pull-request
fgraph land S-0001
# fgraph: error: S-0001 cannot land: delivery.main = "pull-request" carries the record by a record-pull-request in the tracker, and no tracker is set -- set tracker.name with fgraph config set
fgraph land S-0001
# fgraph: error: S-0001 cannot land, nothing is merged: fgraph record push carries the commits of the record alone: 9b1c2d3 docs: write a note changes notes.txt -- nothing is pushed and no record-pull-request is opened
```

Under `pull-request` a landing pushes `main` neither after its merge nor as its
last step. With `delivery.push = true` it ends, after the install, by carrying
the commits of the record `main` holds beyond its remote -- the completion, the
start of the next work item and the progress line of the install -- by one
record-pull-request, as `fgraph record push` does, in one more line. With
`delivery.push = false` nothing is carried: the record waits for `fgraph record
push`.

```sh
fgraph land S-0001
# pushed wi/S-0001-raise-the-stories-fgraph to origin
# opened its pull request: https://dev.azure.com/org/Proj/_git/project/pullrequest/6
# approved its pull request
# completed its pull request
# landed S-0001 at 3e9ae5c
# run: a Story is added -> fgraph status lists it under Backlog
# deleted wi/S-0001-raise-the-stories-fgraph from origin
# carried 1 commit of the record to main by its record-pull-request https://dev.azure.com/org/Proj/_git/project/pullrequest/7 at 5d1e0a2
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
```

A landing through a pull request, with a tracker or without, cuts the branch it
published from the remote once the work item is completed and its local branch
removed: the line `deleted <branch> from <remote>` follows the lines of the
work item. The branch is deleted where it is at the last commit of the source
branch the tracker holds for the merged pull request, as after a squash or a
rebase of the host, or where `main` holds it; one that holds a commit `main`
lacks, as when it was pushed to after the merge, stays, and `left <branch> on
<remote>: it holds a commit main lacks` says so; one that moved between the read
and the push stays too, as `it moved while it was read`. A branch the host
deleted at the merge is no error and says nothing. A deletion the remote refuses
leaves the landing whole with its exit status, and one warning names the push
that deletes it at that commit alone:

```sh
# fgraph: warning: git push --quiet --force-with-lease=refs/heads/wi/S-0001-raise-the-stories-fgraph:3e9ae5c... origin :refs/heads/wi/S-0001-raise-the-stories-fgraph failed: ... -- wi/S-0001-raise-the-stories-fgraph stays on origin, delete it with: git push origin --force-with-lease=refs/heads/wi/S-0001-raise-the-stories-fgraph:3e9ae5c... :refs/heads/wi/S-0001-raise-the-stories-fgraph
```

Only the branch `wi/<id>-...` of that work item is ever deleted: never `main`,
`fgraph/record` or the branch of another work item. The branches left by earlier
landings are not touched.

A record-pull-request not merged within the bound of `fgraph record push` leaves
the work item completed: the landing ends with the line that names that pull
request and `fgraph record push`, exit 0, and the next `fgraph record push` takes
it up. A carry that git, the tracker, a key or a token refuses after the
completion keeps every line of the landing and exits 2, as a failed install
does, saying on the error output that the work item is landed and its record
not carried; `fgraph land` run again is refused as completed already and moves
nothing:

```sh
fgraph land S-0001
# landed S-0001 at 3e9ae5c
# run: a Story is added -> fgraph status lists it under Backlog
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
# fgraph: error: git push --quiet origin refs/heads/main:refs/heads/fgraph/record failed: the remote refused it -- fgraph/record is not pushed and no record-pull-request is opened -- S-0001 is landed at 3e9ae5c, its record is not carried -- run fgraph record push
```

Under `development.approver = developer` the landing, once the pull request of
the work item is merged, completes it, pushes nothing to `main`, opens one
record-pull-request (or takes up the open one) and ends with the two lines that ask
the developer to merge it with a merge commit and name it as open, exit 0; it
approves, completes and waits for nothing:

```sh
fgraph land S-0001
# landed S-0001 at d07eb3f
# run: an action -> another
# merge the record-pull-request https://dev.azure.com/org/Proj/_git/project/pullrequest/2 with a merge commit: a squash or a rebase leaves main holding its commits, which the next record-pull-request carries again
# the record-pull-request https://dev.azure.com/org/Proj/_git/project/pullrequest/2 is open: 1 commit of the record waits for its merge -- run fgraph record push again once it is merged
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
```

#### fgraph land tag

`fgraph land tag` tags `main` at the landing that completes a Feature (`feature-close`), and with `close` also at one that completes a work item standing alone, and tags nothing by default (`none`). The delivery tags `main` at a landing when the record says so:

```toml
[delivery]
push = true
tag = "close"
```

`tag` is `feature-close`, `close` or `none`, `none` by default, so a record
that names none tags nothing, as a landing did before the key. With
`feature-close`, the landing of the last work item of a started Feature -- the
write that completes the Feature -- is tagged with the tag `fgraph release`
makes; with `close` so is the landing of a work item that stands alone, and a
work item under a Feature that is not its last tags nothing under either. The
version is the next minor for a Story or a Bug and the next patch for an Upkeep
or a Spike, counted with the work completed since the last `v*` tag, and
`v0.1.0` when there is none. The tag is on the commit of the landing, made
after the first push of `main` and before the write that completes the work
item, and pushed itself under `push = true`; so the record inside the tagged
tree still lists the work item InProgress, the cost of completing after the
tag. A tag made by a landing bumps no version in a file of the project, whatever
`delivery.bump` holds:

```sh
fgraph land S-0001 --message "feat: land the Stories listed under Backlog"
# landed S-0001 at 3e9ae5c
# run: a Story is added -> fgraph status lists it under Backlog
# pushed main to origin
# tagged v0.1.0 at 3e9ae5c
# pushed v0.1.0 to origin
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
```

A landing of the last Story of a Feature says the Feature completed after the
first line, as `completed F-0001 at 3e9ae5c`. A tag git refuses, or its push,
leaves the Story merged and not completed, as a push of `main` refused does,
and exits 2 ending with its line, `-- v0.1.0 is tagged at 3e9ae5c, it is not
pushed -- run git push origin refs/tags/v0.1.0:refs/tags/v0.1.0 -- S-0001 is
merged at 3e9ae5c and not completed -- run fgraph land S-0001 again`; the
Feature stays as it was. Run `fgraph land` again once the
cause is gone: a landing taken up whose commit the last `v*` tag is on makes no
second tag and pushes that one. A push of `main` refused makes no tag. It is a
step of a landing, so with the development off it tags nothing: `fgraph
complete` of the last work item completes the Feature with no tag, and
`fgraph release` tags it. Any other value is refused naming the three,
`delivery.tag is "sometimes": it takes feature-close, close or none`.

Under `delivery.tag = "close"` or `"feature-close"` the tag of the landing waits
for that carry: it is made on the head of `main`, which the remote `main` holds
once the record is carried, and pushed, as a release does, so the tag never
names a commit the remote `main` lacks:

```sh
fgraph land S-0001
# landed S-0001 at 3e9ae5c
# run: a Story is added -> fgraph status lists it under Backlog
# carried 1 commit of the record to main by its record-pull-request https://dev.azure.com/org/Proj/_git/project/pullrequest/7 at 5d1e0a2
# tagged v0.1.0 at 5d1e0a2
# pushed v0.1.0 to origin
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
```

While the remote `main` lacks commits of `main` -- the record-pull-request left
open, or a carry refused -- the landing tags nothing and ends with one line that
names the tag and the command that makes it: `fgraph release --version v0.1.0`,
which carries the record first and tags after (`fgraph verify` first, as a
release asks), with `--approved` at its end where `delivery.approver =
"developer"`, since a release without it is refused. A work item that is landed
is not landed twice, so that command is the one that makes the tag:

```sh
fgraph land S-0001
# landed S-0001 at 3e9ae5c
# run: a Story is added -> fgraph status lists it under Backlog
# the record-pull-request https://dev.azure.com/org/Proj/_git/project/pullrequest/7 is open: 1 commit of the record waits for its merge -- run fgraph record push again once it is merged
# v0.1.0 is not tagged: main holds commits its remote lacks -- run fgraph release --version v0.1.0
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
```

The work item is completed by the time the tag is made, so a refusal of it is
never one of a work item to land again: the lines of the landing stay on the
output, the refusal ends the error output and the status is 2. A push of the tag
that git refuses keeps `tagged v0.1.0 at 5d1e0a2` among the lines and ends with
the command that pushes it, `git push origin refs/tags/v0.1.0:refs/tags/v0.1.0`;
a tag that git refuses to make ends with `main is not tagged v0.1.0 -- run fgraph
release --version v0.1.0`, with `--approved` at its end where `delivery.approver
= "developer"`.

### fgraph sync

`fgraph sync` merges `main` into the branch of a started work item. When `main` moved since the start -- another work item landed first --
`fgraph sync`, run in the worktree of the started work item, merges the local
branch `main` into its branch by one merge commit, never a rebase and with no
fetch:

```sh
cd ../project.worktrees/S-0001-raise-the-stories-fgraph
fgraph sync
# merged main into wi/S-0001-raise-the-stories-fgraph at <a sha>
```

The commit is worded `chore: merge main into <branch>`. A branch that holds
`main` already says `<branch> holds main already at <sha>`, exits 0 and makes
no commit. A `main` that conflicts with the branch is not merged:

```sh
fgraph sync
# fgraph: error: main does not merge into wi/S-0001-...: conflict in <file> -- nothing is merged, the branch is as it was
```

`fgraph land` of the same branch on that conflict is refused in one line that
names the files in conflict and `fgraph sync`; the merge it held is aborted, so
nothing is merged and `main` is left as it was (B-0065):

```sh
fgraph land S-0001 --message "feat: land the first Story"
# fgraph: error: S-0001 cannot land: main and wi/S-0001-raise-the-stories-fgraph conflict in notes.txt -- nothing is merged; run fgraph sync in its worktree
```

The merge is then yours, `git merge main` in the worktree. The refusals of
exit 2 are the development off, outside a git work tree, on `main` or on a
branch no work item owns, and a tracked file changed and not committed (an
untracked file is left alone).

### fgraph commit

`fgraph commit` commits the work of a Task in its worktree, with the ids of the work item and the Task in the message. `fgraph commit T-0001 --message TEXT` commits the work of a Task: every file changed and not committed in
the work tree of the started Task, in one commit whose message is the text given with the ids of
the work item and the Task at its end. A message that already ends in those ids, in either spelling, has them stripped first, so they are cited once, and the error output then says one line for it (B-0117). It commits a named file removed with `git rm` and both
paths of a named `git mv`, so the brief names both paths of a rename (B-0062). It says the sha, which `fgraph complete` takes, and does
not complete the Task. It commits every changed file that its brief names, whatever the title or expected output of another open Task of the work item names, with no warning about another Task's file (B-0133); a changed file its brief does not name is refused (B-0098). It runs the check of the Task first, in the worktree of the work item, files not committed
included, and a check that exits with another status than 0 refuses the commit, exit 2, with
`T-0001 cannot commit: its check "<command>" exited with status <n>` (B-0093); a Task with no
check runs none. The commit of the last open Task of a work item, every other Task of it
completed or removed, then runs the gate of `development.gate` in the worktree, after the check
of the Task, and a gate that exits with another status than 0 refuses the commit, exit 2, with
`T-0001 cannot commit: it is the last open Task of S-0001 and its gate development.gate =
"<command>" exited with status <n> -- nothing is committed`. No gate is run with another Task
open, with no gate set, with the development off or with the work item blocked; `fgraph land`
keeps its own run of the gate. The tool commit of `fgraph mcp` answers that refusal as a tool error whose text holds the last 20 lines the gate printed, before its refusal line, and the tool land answers a refused gate the same way; the tools commit and complete answer a failing check of a Task the same way, one text of the lines the check printed, at most its last 20, then the `cannot commit` or `cannot complete` line, and nothing of the check is written to the error stream of the server (B-0251); the command line prints the gate's output as it runs, as before. A changed file the brief does not name refuses the whole commit,
exit 2, and nothing is committed:

```sh
fgraph commit T-0001 --message 'fix: name the gate'
# committed T-0001 of S-0001 at 3e9ae5c...
fgraph complete T-0001 --commit 3e9ae5c
# a file the brief does not name:
# fgraph: error: T-0001 cannot commit: its brief does not name other.txt -- nothing is committed; take each back or have the brief name it
```

A commit made in the worktree of a work item also reads the checkout of main: each file changed
and not committed there, never a path git ignores and never a file of the record, is named by
one warning line on the error output, exit 0, the commit made as before. A landing that runs its
gate on main holds its merge there; the merge is left out, as the files are compared with the tree
that merge gives, so a file changed beside it or after it is named and the files of the merge are
not. A merge held by hand, untouched, is silent as well (B-0248). Under the trunk the
checkout is the tree of the commit and nothing is said.

```sh
fgraph commit T-0001 --message 'fix: name the gate'
# committed T-0001 of S-0001 at 3e9ae5c...
# fgraph: warning: the checkout of main holds changes not committed: other.txt -- the commit of T-0001 leaves them where they are
```

### fgraph status

`fgraph status` lists the work of the record by bucket. The buckets past the Backlog list the last one in on top: InProgress the work
item started last, Completed the one completed last. Work items started or
completed at one time are listed by kind and number. A Feature is placed
among them by its work items: under InProgress by the one started last, under
Completed by the one completed last:

```sh
fgraph status
# Backlog (0)
# In Progress (2/3)
#   B-0001  0/2 T  0d  Cut the tracebacks fgraph --dir prints for a file from 1 to 0
#   S-0003  1/3 T  0d  Raise the kinds of work item fgraph adds from 2 to 3
# Completed (3)
#   U-0002  757fbaf  Cut the lines one kind of work item holds from 885 to 250
#   F-0001  Raise the kinds of work a project tracks with fgraph from 1 to 5
#   S-0002  87c0307  Raise the kinds of work item fgraph adds from 1 to 2
```

`fgraph status` lists the headings in the order above, and then how many more
the heading holds: unless the configuration says otherwise (`status.backlog`,
`status.in-progress`, `status.completed` and `status.removed`), every item of
InProgress, and the top 5 of the Backlog, Completed and Removed, then `... N more`
and, under the Backlog, `M can start` and `next ID` on lines of their own, M the items of the whole Backlog that can start and ID the next one to start, shown or hidden. A Feature counts as one item, as a work
item does. The count beside the heading stays that of all its items:

```sh
fgraph status
# Backlog (0)
# In Progress (0/3)
# Completed (7)
#   S-0007  e82af5a  Raise the kinds of work item fgraph takes to Completed from 3 to 4
#   S-0006  c29f1b7  Raise the kinds of work item fgraph takes to Completed from 2 to 3
#   S-0005  c399b40  Raise the kinds of work item fgraph takes to Completed from 1 to 2
#   S-0004  87c0307  Raise the kinds of work item fgraph adds and lists from 1 to 2
#   S-0003  4f1ae12  Raise the buckets a Story can reach from 2 to 3
#   ... 2 more
```

Above the first heading it lists the notes of local/inbox, a folder `fgraph init` keeps out of git, above the Backlog: `Inbox (n)`, then the name of each note, one a line, sorted, the first 5 and then `... N more` (`status.inbox` sets the count or `all`, and `--all` lists every one); nothing when there is none. In a worktree of a work item, `fgraph status`, a frame of `fgraph watch` and `fgraph context` each list the notes of local/inbox in the checkout of main. The JSON holds no such key (S-0204).

After In Progress it lists the outside items in progress that the last `fgraph tracker pull` saw: `Outside in progress (N), seen AGE ago`, then one line each of the external name, the type, the state, the title and who changed it last, the first 5 and then `... N more` (`status.outside` sets the count or `all`, and `--all` lists every one). `AGE` is the time since that pull, as `3h` or `2d`. `In Progress (1/3)` keeps its own count: an outside item is no item of the record, so it counts against no limit, and the order of the Backlog, a start and a release never see it. A pull that read none leaves the heading alone, `Outside in progress (0), seen 3h ago`; the block is absent until a pull has run. `fgraph status` reads the file `local/outside.toml` of the record of main, also from a worktree of a work item, and calls no tracker. `--short` prints the same text, `--board` lists none, and a frame of `fgraph watch` lists the block as `fgraph status` does, aged to the time of the frame; `fgraph context` lists none. A file that cannot be read ends `fgraph status` with status 2 naming it. The JSON holds the block under `outside` (see Status as JSON of `docs/domain-model.md`).

```sh
fgraph status
# In Progress (1/3)
#   S-0001  0/1 T  0d  first
# Outside in progress (7), seen 3h ago
#   AB#10  Impediment  Doing  Outside work 10  Ada
#   AB#11  Impediment  Doing  Outside work 11  Ada
#   AB#12  Impediment  Doing  Outside work 12  Ada
#   AB#13  Impediment  Doing  Outside work 13  Ada
#   AB#14  Impediment  Doing  Outside work 14  Ada
#   ... 2 more
# Completed (0)
```

A Backlog of seven under a plain `fgraph status` lists its first five lines:

```sh
fgraph status
# Backlog (7)
#   S-0001  [1 T]  Add the show command
#   S-0002  [1 T]  Add the list command
#   S-0003  [2 T]  Add the move command
#   S-0004  [1 T]  Add the find command
#   S-0005  [1 T]  Add the sort command
#   ... 2 more
#   7 can start
#   next S-0001
# In Progress (0/3)
# Completed (0)
```

`fgraph status --backlog` lists the whole Backlog and leaves Completed and
Removed short; `fgraph status --all` lists every item of every bucket, with no such line.

On a terminal `fgraph status` cuts each line to the width of the terminal and
ends a line it cut with `...`, so every item stays on one line. The commit of
a completed work item, when it has one, stands before its title, where a cut
keeps it:

```sh
fgraph status        # on a terminal 60 columns wide
# Backlog (0)
# In Progress (0/3)
# Completed (7)
#   S-0007  e82af5a  Raise the kinds of work item fgraph ta...
#   S-0006  c29f1b7  Raise the kinds of work item fgraph ta...
#   ...
```

Written to a pipe or a file, `fgraph status | less` or `fgraph status > f`,
every line is whole. Only status is cut, and the frames of `fgraph watch`
with it; `fgraph show` writes as before.

A reader that closes the pipe, as `head` does in `fgraph knowledge | head`, stops only the
printing: the command goes on, so one that writes has written all of it, and its warnings on
stderr and a status of its own that is not 0 are kept. A run that ended 0 ends 141, as `git log`
does, with nothing of fgraph's on stderr. `fgraph watch` ends at its next wait. `fgraph mcp` ends
0 instead, with nothing on stderr, once its reader has closed (see its section).

The same holds for the check of a Task and the gate of a landing: fgraph reads their output and
prints it on as it comes, so a reader that closes does not end them with SIGPIPE, and a check
that passes still passes. They end with the command: fgraph does not wait for a process they
leave behind. A terminal or a file is left to them, a terminal with its color. When fgraph is
read through a pipe, a process they leave behind gets a broken pipe when it prints later, so it
must write to a file of its own.

Started with stdin, stdout or stderr closed, fgraph opens the null device on that file, as git
does, so what it writes there is dropped and the command does its work and ends with the status
it has with the file open.

The headings of status, of a frame and of `fgraph context` are the words
Backlog, In Progress, Completed and Removed (S-0200, the developer's request of 2026-12-01).
The JSON of status names the buckets backlog, in-progress, completed and removed, and so
do the keys of the configuration.

fgraph prints the four buckets in kebab case -- backlog, in-progress, completed, removed -- in
every text and every JSON document, the developer's decision of 2026-11-23 (S-0137); this
page names them in its prose as before.

A work item in Backlog is listed with the count of its Tasks in brackets, `[]` while it holds
none.

`fgraph status` marks the line of a work item in Backlog that waits: it starts
with `~`, and the line of what it depends on, `-- depends on` and each id it depends on that is not
completed, stands on a line of its own below it, beginning under its id; that line opens with --.
The mark is gone once each is completed; a block, marked `!`, says
`waiting on` a person. A Feature in Backlog carries it when its first work item
waits.

`fgraph status` counts every work item that can start now, within
`[limits] started` and `[development] parallel` less the work items started: first the work items in
Backlog of a started Feature, then the lines of the Backlog that `fgraph start`
would take, a work item that waits for nothing or a Feature whose first work
item waits for nothing, which takes one place. With `parallel = 3` and one work
item started, two lines can start (S-0003 and S-0004 below: S-0002 waits for
S-0004, and the limit leaves out S-0005). The text marks none of them: a line of the Backlog
that can start carries no mark, `[N T]` telling a planned line and `[]` one that is not; which
lines can start is read from `can_start` of the JSON, from the more-line and from `fgraph start`
with no id. The marks left are `@`, `~`, `!` and `=>`, the set the developer chose on
2026-11-23 from three (S-0139): a greater-than sign at the start of a line pasted into Markdown
opens a quote and a question mark is special in a search by a regular expression, and these
are neither. The developer dropped the mark of a line that can start, the equals sign, on
2026-11-24 (S-0152). With `parallel` left out every one that waits for nothing can start, up to `limits.started`;
with the development off the next to start alone, as before. With the development on a line can
start only once planned: a work item holds a Task, and a Feature needs Tasks on its first work item alone, the first of its
Backlog in start order (a later one is refused at its own start for having none); with `development.driver` set to `agent` planned also means each
work item holds a complexity, and with the driver a developer the Tasks alone
decide; a line not planned reads `[]`, and with the
development off the Tasks are not read. The cut Backlog of `fgraph status` and of a frame of `fgraph watch` is followed by three lines of their own, `... N more`, `M can start` and `next ID` (S-0202):
M counts every item of the Backlog that can start, shown or left out, and ID is the first of
them, the next to start, shown or hidden; with nothing that can start it reads `... N more`
with no count and no next. The JSON holds `can_start` and `next_to_start` as before (S-0195). What `fgraph status` and `fgraph watch` name as able to start is held to `limits.started`, the started work items with a blocked one not counted, as well as to `development.parallel`; `limits.agent` is not read by them, `fgraph start` with no id never being refused for it (S-0205). A line whose work item names a file that a started or blocked work item names, outside `development.shared_paths`, is named by neither `can_start` nor `next_to_start`, since `fgraph start` would refuse it for that file (B-0132). No `next` command is added. This replaces the next to start
alone of S-0086.

```sh
fgraph status --backlog   # parallel = 3, S-0001 started, S-0002 waits for S-0004
# Backlog (4)
# ~ S-0002  []  a second title
#   -- depends on S-0004
#   S-0003  []  a third title
#   S-0004  []  a fourth title
#   S-0005  []  a fifth title
# In Progress (1/3)
#   S-0001  0/1 T  0d  a first title
```

Under `limits.started`, 3 when it is left out, `fgraph status` and `fgraph watch` head In Progress with the work items started against the limit, `In Progress (2/3)`, a blocked work item not counted, as the refusal of a start counts. Each work item of the bucket shows the whole days since its start, `3d`, `0d` on the day it started, after its Tasks count. With the limit lifted by `all` nothing is shown: the heading is its count and no line holds an age. The JSON and the keys of the configuration are unchanged, and `fgraph context` shows neither (S-0217).

```sh
fgraph status   # limits.started = 3, S-0001 started three days ago, S-0002 one day ago
# In Progress (2/3)
#   S-0001  0/1 T  3d  a first title
#   S-0002  0/1 T  1d  a second title
```

`fgraph status --board` prints Backlog, In Progress and Completed side by side as three columns, one line per item, `id  title` cut to the column with `...`, each headed as `fgraph status` heads its bucket. Removed and the Inbox are left out; each column holds the first lines the `status.*` cuts allow and ends with `... N more` (`--all` and `--backlog` work as they do for the list); the block Risks above the columns is cut at `status.risks`. A column is `(width - 6) // 3` wide and the board needs 66 columns, 80 when there is no terminal; on a narrower terminal the list `fgraph status` prints follows one line that says why. `fgraph watch --board` shows the same text under the head line of its frame. No key of the JSON or of the configuration changes. Features nested, marks and the Inbox are not in the board yet (S-0218).

```sh
fgraph status --board   # 80 columns
# Backlog (1)              | In Progress (1/3)        | Completed (1)
# S-0003  title 3          | S-0002  title 2          | S-0001  title 1
fgraph status --board   # 50 columns
# board needs 66 columns, has 50: as a list
```

`fgraph status --format json` prints the same view as one JSON document another
tool reads, such as the SessionStart hook of an agent harness: each bucket with
its count and every item of it, not the top of it, the Tasks of each work item with
their state, the reason and what a block waits on, the ids a work item waits for,
and the next to start. A Feature holds in `work_items` every work item under it,
in any state -- Backlog, started, blocked, completed or removed -- where the text
lists the started ones and, under a Feature in progress, the completed ones. `text` is the
default and prints what `fgraph status` has
always printed; another word is refused naming both, with exit 2. `--all` changes
nothing for JSON, which lists every item anyway, and neither does `--backlog`;
`fgraph watch` stays text.
`fgraph status --format json --short` prints the same document cut for a reader with a bound:
each bucket with its whole count and its first items, as many as the tops of the configuration
list, and no Tasks under a work item; `can_start`, `next_to_start` and `ready_for_review` stay
whole; `--short` changes nothing for text.
The keys are sorted, so two runs on one record at one time of the clock print the same bytes; every key is
listed in `docs/domain-model.md`, section Status as JSON.

The document holds the open Risks under `risks`, a list of items shaped as a work item of a
bucket, `kind` `risk`, in the order they were filed, `[]` for none (S-0318). A Risk is in no
bucket while it is open, so no `count` and no `can_start` holds it; under `--short` the list is
whole and a Risk holds no `tasks`. A Risk removed is an item of the bucket `removed`.

The document lists in `can_start` the ids of every work item that can start now, in
the order of the Backlog, and `[]` for none; `next_to_start`
stays, the first of them or `null`. It lists in `ready_for_review` the ids of every work
item marked `@`, in the order the text lists them, and `[]` for none; no item holds a key
for it.

Every work item of the full document (not of the `--short` one, which the tool `status` of
`fgraph mcp` prints) holds `flow`: `null` before its start and once removed, else
`lead_seconds` (from the time it was created to its end), `cycle_seconds` (from its start to its
end) and `held_share` (the share of its lead time it was held in the Backlog before its start,
from 0 to 1 in two places). The end of a completed work item is the time it was completed, that
of one in progress the clock. The text of `fgraph status --times` lists the same on a line below
the item, `lead 4d, cycle 3d, held 25%`, each time by its largest whole unit, `d`, `h` or `m`;
the text without `--times`, and `fgraph watch`, list none. A Feature lists none of its own, and
the read writes nothing.

```sh
fgraph status --times
# Backlog (0)
# In Progress (1/3)
#   S-0001  1/2 T  3d  Raise the Stories fgraph lists
#   lead 4d, cycle 3d, held 25%
# Completed (0)
```

```sh
fgraph status --format json
# {
#   "buckets": [
#     {
#       "count": 1,
#       "items": [
#         {
#           "agent": null,
#           "block": null,
#           "commit": null,
#           "complexity": null,
#           "id": "S-0001",
#           "kind": "story",
#           "progress": {
#             "completed": 0,
#             "total": 1
#           },
#           "reason": null,
#           "state": "started",
#           "superseded_by": null,
#           "tasks": [
#             {
#               "commit": null,
#               "id": "T-0001",
#               "reason": "no key",
#               "state": "blocked",
#               "title": "Write the command",
#               "waiting_on": "developer"
#             }
#           ],
#           "title": "Add the show command",
#           "waits_for": []
#         }
#       ],
#       "name": "in-progress"
#     }
#   ],
#   "can_start": [],
#   "next_to_start": null,
#   "ready_for_review": [],
#   "risks": []
# }
```

The example is cut to one bucket: the document always lists all four, in the order
of the flow, Removed too, with a count of 0 and an empty list when it holds nothing.

`fgraph status` and `fgraph context` list the open Risks in a block of their own (S-0318), above
the Backlog and below the Inbox, headed with their count and one line each, `id  title`, in the
order they were filed; with no open Risk the block is not printed:

```sh
fgraph status
# Risks (2)
#   R-0001  The push of main is refused by the host
#   R-0002  The record of a worktree is read as that of main
# Backlog (1)
#   S-0001  []  Add the show command
# In Progress (0/3)
# Completed (0)
```

The block lists the first 5 open Risks, the first filed, then `... N more`, its heading counting
all of them; `status.risks` sets the count or `all`, and `--all` lists every one. `--backlog` leaves
the cut as it is, and it is the same under `--times`, where a Risk holds no times. A Risk under a
Feature is listed in the block and, with its bucket, in the block of `fgraph show` of the Feature
(S-0322, under fgraph add risk). An open Risk is no line of the Backlog: it is not in its count, the lines
`... N more`, `M can start` and `next ID` do not hold it, and `fgraph start` with no id never takes it, whatever
its complexity. `fgraph status --board` prints the block above its three columns, cut at
`status.risks`; a frame of `fgraph watch` holds the block as `fgraph status` prints it (S-0325).
The JSON of status holds every open Risk under `risks`, whatever the cut (see Status as JSON of
`docs/domain-model.md`). A Risk removed is a line of Removed with its
reason, one item of the cut `status.removed` as any other, and not in the block; one removed with
its Feature is on no line of its own, as the work items removed with it.

`fgraph status` lists a Feature inside its bucket, as one line in place of
its work items: its id, its progress and its title. Here a Story that stands
alone, S-0002, was added after the Feature, and the Story under the Feature
is on no line of its own:

```sh
fgraph status --backlog
# Backlog (2)
#   F-0001  [1 W]  Raise the kinds of work a project tracks with fgraph from 1 to 5
#   S-0002  []  Raise the kinds of work item fgraph adds from 1 to 2
# In Progress (0/3)
# Completed (0)
```

The count of a Feature: a Feature of the Backlog reads [n W], n the work items
it holds, [] when it holds none. A Feature in progress reads `n/m W`, the work
items of the Feature completed of all it holds, so one of three completed reads
`1/3 W`, and two are still to be done. A removed work item is counted in
neither number. A Feature under Completed is listed with its commit and no
count of its work items.

A Feature holds a place of its own in the Backlog: it joins the end when it
is added, after the work items and the Features `fgraph reorder` placed and
those added before it, and `fgraph reorder` places it as a work item (under fgraph reorder).
It is counted once, beside the heading and toward the top of it (below). A
Feature in progress lists every work item in Backlog it holds: each takes one line under it, after the started
ones and before the completed ones, marked `~` when it waits, whether or not it can start, and
`fgraph show` says what it waits on. A Feature in the Backlog lists none of them. A completed one of a
Feature in progress stays listed under its line, counted beside no heading; those
of a completed or a removed Feature stay on no line. They are counted in its
progress, and `fgraph show F-0001` lists each with its bucket. A removed one keeps its line under
Removed, unless the Feature itself is removed: that Feature is listed there
in place of its work items (under fgraph remove).

The started Feature is listed under InProgress, and its started work item
under its line, indented, with its progress and its Task being worked:

```sh
fgraph status
# Backlog (1)
#   S-0002  []  Raise the kinds of work item fgraph adds from 1 to 2
# In Progress (1/3)
#   F-0001  0/2 W  Raise the kinds of work a project tracks with fgraph from 1 to 5
#     S-0001  0/1 T  0d  Raise the Stories fgraph lists under Backlog from 0 to 1
#       => T-0001  Add the show command to src/flowgraph/cli.py, listing a Story
#   ~ S-0003  []  Raise the Stories fgraph lists under Backlog from 1 to 2
# Completed (0)
```

The lines under a Feature belong to it: they count neither beside the heading
nor toward the top of the heading.

### fgraph watch

`fgraph watch` follows the record live: a frame opens with one line of its
own, the work items of the record completed of those it holds and
the time of the frame, and a second, `record: <path>`, the record it reads:
the `.fgraph` the run reads, the record of main, on main and in a worktree of a work item alike.
Then it lists what `fgraph status` lists: the block of the open
Risks, `Risks (n)`, whatever `watch.buckets` says (S-0325), then the buckets
`watch.buckets` names; the line is cut to the width and counts toward the
height as any other, so on a short terminal the block is kept before the Backlog. Watch writes a frame, waits 5 seconds and writes the
next, each frame read anew from the record and its configuration, so a setting changed while
it runs shows in the next frame; a configuration broken while it runs ends it with exit 2,
naming the file. On a terminal a frame replaces
the one before it, each line cut to the width the terminal has then, and a
frame as tall as the terminal or taller is cut to one line under its height,
its last line naming the lines it left out (`... 5 more lines`); written to a
pipe or a file the frames follow each other, every line whole, each one
reaching the pipe as it is written, so `fgraph watch | cat` shows a frame
every interval. Ctrl-C ends
it, with exit 0; a reader that closes the pipe ends it at the next wait, with exit 141
and nothing on stderr (see `fgraph status`):

```sh
fgraph watch            # a frame every 5 seconds, until Ctrl-C
fgraph watch -n 2       # a frame every 2 seconds; -n 0.5 for two a second
fgraph watch --all      # every item in each frame, as fgraph status --all
fgraph watch --backlog   # the whole Backlog in each frame
fgraph watch --count 3  # three frames, then exit 0
```

```sh
fgraph watch --count 1
# 12/40 W  2026-11-23 14:05:09+00:00
# record: /path/to/project/.fgraph
# Backlog (28)
#   S-0041  []  Raise the kinds of work item fgraph adds from 1 to 2
# ...
```

The count is that of every work item, under a Feature or standing alone, a
removed one not held; the time is the one the clock of the run gives, in the zone `time.zone`
names with its offset (`2026-01-02 01:30:00+02:00`), in UTC (`+00:00`) left out.
`fgraph status` prints no such line and its JSON holds no such key.
The `record:` line is cut to the width as any other line (S-0201).

Every other time that fgraph prints in text is a day: with `time.zone` left
out, the day in UTC followed by UTC, as 2026-01-01 UTC (S-0197); set, the day
in the zone said by its abbreviation, as 2026-01-02 EET, and in summer
2026-07-02 EEST (S-0277). So it is in `show`, `knowledge`, `about`, `brief`
and `context`. The times of the JSON hold +00:00 whatever the zone.

A frame shows the block of the open Risks and the buckets `watch.buckets` names.

So a Story started while `fgraph watch` runs is listed under InProgress in
its next frame, and on main the frames read a started Story where its Tasks
are written, as `fgraph status` does. A `-n` or a `--count` that is no
positive number exits 2 and writes no frame.

### fgraph flow

`fgraph flow` (S-0219) prints the flow of the whole record: for the last 4 weeks, `--weeks N`, the
work items completed per week, this week first, a week being 7 x 24 hours ending at the clock; and
the median and the longest cycle time of the last 10 completed work items, `--last N`, each from
its start to its completion by its largest whole unit, `d`, `h` or `m`, with the id of the
longest. A work item counts in the week its completion falls in; Features, Tasks and removed items
are not counted, and a work item completed with no start is counted per week and left out of the
cycle time. Beside the work items completed, each week also counts the terms added per week, the
knowledge lines noted per week and the knowledge lines superseded per week, in the same windows: a
term at the time it was added, a knowledge line of a work item or Feature at the time it was noted
(progress is not counted), and a superseded line once, in the week of the first line that
supersedes it. `--format json` prints the same numbers as one document with the sorted keys
`cycle`, `knowledge` (with `noted` and `superseded`), `terms` and `throughput`; with no completed
work item the median and the longest are `none` in the text and `null` in the document. It reads
the clock, writes nothing and takes no lock; a count below 1 or a format other than `text` and
`json` is refused with exit 2.

```sh
fgraph flow
# throughput, completed per week, last 4 weeks
#   this week  2  terms 1  noted 1  superseded 1
#   1 week ago  1  terms 0  noted 0  superseded 0
#   2 weeks ago  0  terms 0  noted 0  superseded 0
#   3 weeks ago  0  terms 0  noted 0  superseded 0
# cycle time, last 10 completed work items
#   median 2h, longest 1d (S-0001)
```

```sh
fgraph flow --weeks 2 --last 1 --format json
# {
#   "cycle": {
#     "count": 1,
#     "longest": {
#       "id": "S-0002",
#       "seconds": 7200
#     },
#     "median_seconds": 7200
#   },
#   "knowledge": {
#     "noted": {
#       "weeks": [
#         1,
#         0
#       ]
#     },
#     "superseded": {
#       "weeks": [
#         1,
#         0
#       ]
#     }
#   },
#   "terms": {
#     "weeks": [
#       1,
#       0
#     ]
#   },
#   "throughput": {
#     "weeks": [
#       2,
#       1
#     ]
#   }
# }
```

`fgraph flow --about TERM` (S-0295) prints the movement of one term in the same weeks, `--weeks N`,
this week first: the work items completed directly about the term, never about a term below it, and
the commits that changed a file of the term. The files of a term are those `fgraph about TERM`
lists, with the coarseness that read states (a file of an item about two terms is carried by both,
and the folder of the record is left out); a commit is any commit of the history of the checkout,
whichever item made it or none, counted once whatever the number of its files, in the week of its
committer date, a merge by what it brought to its first parent, so a commit of a side branch is not
counted on its own date. Outside a git work tree the term has no file and the commits are 0. Then
it lists the open Bugs about the term, those in the Backlog or in progress, and the work items
about it that can start, read as `fgraph status` reads it, with the limit of the configuration;
each by its id, a Feature never. `--format json` prints the same numbers as one document with the
sorted keys `about`, `can_start`, `commits`, `completed` and `open_bugs`. `--last` is read and not
used with a term. A name that is no term is refused with exit 2, naming it. `fgraph flow` with no
`--about` prints what it printed before.

```sh
fgraph flow --about shipment --weeks 3
# term shipment, last 3 weeks
#   this week  completed 1  commits 1
#   1 week ago  completed 1  commits 1
#   2 weeks ago  completed 0  commits 1
# open Bugs (2)
#   B-0001
#   B-0002
# can start (1)
#   S-0004
```

```sh
fgraph flow --about shipment --weeks 3 --format json
# {
#   "about": "shipment",
#   "can_start": [
#     "S-0004"
#   ],
#   "commits": {
#     "weeks": [
#       1,
#       1,
#       1
#     ]
#   },
#   "completed": {
#     "weeks": [
#       1,
#       1,
#       0
#     ]
#   },
#   "open_bugs": [
#     "B-0001",
#     "B-0002"
#   ]
# }
```

## Knowledge and decisions

### fgraph note

`fgraph note` adds a finding, a decision or a deviation to a work item, or a progress note to a Task. A work item keeps what the work learned as lines of knowledge. `fgraph note`
appends a finding, a decision or a deviation to a work item in any state, Completed and Removed included,
as one write and one commit of the record; `fgraph show` lists the lines after
the Tasks, each with its kind, the date it was noted and its text, and no
heading when there is none. A note takes `--mark standing` or `--mark open`, the
mark of the line, listed after its text; another word is refused. A note takes
exactly one of `--finding`, `--decision`, `--deviation` and `--progress`, with
its text:

```sh
fgraph note S-0001 --finding "the file holds the lines in the order noted"
# noted S-0001

fgraph note S-0001 --decision "keep one store"
# noted S-0001

fgraph note S-0001 --deviation "the second Task was dropped"
# noted S-0001

fgraph show S-0001
# ...
# Tasks (1)
#   T-0001  Add the show command to src/flowgraph/cli.py, listing a Story
#     expected output  changed: src/flowgraph/cli.py gains the show command
# Knowledge (3)
#   finding  2026-11-22 UTC  the file holds the lines in the order noted
#   decision  2026-11-22 UTC  keep one store
#   deviation  2026-11-22 UTC  the second Task was dropped
```

A Feature keeps knowledge lines as a work item does, in any state, and
`fgraph show` lists them after its work items:

```sh
fgraph note F-0001 --decision "the budget is agreed"
# noted F-0001

fgraph show F-0001
# ...
# Work items (2)
#   S-0001  Add the show command to src/flowgraph/cli.py  completed
#   S-0002  Add the note command to src/flowgraph/cli.py  backlog
# Knowledge (1)
#   decision  2026-11-22 UTC  the budget is agreed
```

A work item also keeps progress lines, where the work stands: a hand-off, a
structure note, the red line of a Task. `fgraph note ID --progress TEXT` keeps
one on a work item in any state, or on a Task of it, kept on its work item and
naming the Task, as one write and one commit. A progress line is no knowledge:
`fgraph knowledge` never lists it, and it takes no `--about`, no `--governs`,
no `--mark`, no `--side` and no `--supersedes`, each refused naming the option, as
`a progress line takes no --mark: it is no knowledge line`,
`a progress line takes no --side: it is no knowledge line` and
`a progress line takes no --supersedes: it is no knowledge line`; a Feature takes
none. `fgraph show` lists the lines of a Task under it, and
those of the work item under `Progress (n)` after the knowledge lines:

```sh
fgraph note S-0001 --progress "the parser is read; next the show"
# noted S-0001

fgraph note T-0001 --progress "red: 1 failed"
# noted T-0001 of S-0001

fgraph show S-0001
# ...
# Tasks (1)
#   T-0001  Add the show command to src/flowgraph/cli.py, listing a Story
#     bucket           in-progress
#     expected output  changed: src/flowgraph/cli.py gains the show command
#     progress         2026-11-22 UTC  red: 1 failed
# Progress (1)
#   2026-11-22 UTC  the parser is read; next the show
```

A line of knowledge may be marked when it is noted: `--mark open` for a line not
settled yet, `--mark standing` for one that holds until a later line
supersedes it.
`fgraph show` and `fgraph knowledge` list the mark right after the text:

```sh
fgraph note S-0001 --finding "is the queue one file too" --mark open
# noted S-0001

fgraph note S-0001 --decision "keep one file per item" --mark standing
# noted S-0001

fgraph show S-0001
# ...
# Knowledge (2)
#   finding  2026-11-22 UTC  is the queue one file too  (open)
#   decision  2026-11-22 UTC  keep one file per item  (standing)
```

A line of knowledge may also be placed on a side when it is noted, `--side
project` for the domain of what the repository builds and `--side process` for
the way it is built. `fgraph show`, `fgraph about`, `fgraph brief` and
`fgraph knowledge` end the line with `(side project)` or `(side process)` right
after its mark, and with nothing for a line noted with no side, which stays
unplaced and is never guessed. The JSON of each holds the key `side`, the word
or null. Another word exits 2 naming `project` and `process`, and a progress
line takes no `--side`:

```sh
fgraph note S-0001 --finding TEXT --side project
# noted S-0001

fgraph knowledge
# 2026-11-22 UTC  finding  S-0001#3  TEXT  (side project)

fgraph note S-0001 --finding TEXT --side nothing
# fgraph note: error: argument --side: invalid choice: 'nothing' (choose from 'project', 'process')

fgraph note S-0001 --progress TEXT --side project
# fgraph: error: a progress line takes no --side: it is no knowledge line
```

A line is never amended or removed, but for its side, set once by fgraph place. The id of a Task with a kind of knowledge,
an id the record does not hold, a blank text and a note with none or more than one of the four exit 2 and write nothing. With the development on, a
started work item is noted in its worktree, as its Tasks are written, and every
other one, a Feature too, on `main`; the branch of a work item writes that work
item alone, so a Feature is not noted there.
A later line supersedes an earlier one with `--supersedes REF`, once per line
it supersedes, by the ref `fgraph knowledge` lists, of the same item or of any
other. The later line keeps the refs and the earlier one is left as written;
`fgraph show` ends the superseded line with the refs of the lines that
supersede it, as `(superseded by S-0001#2)`. A ref that names no line exits 2 and writes nothing, with
`--supersedes names S-0001#9, which is no knowledge line of the record: fgraph
knowledge lists each line with its ref`:

```sh
fgraph note S-0001 --decision "keep one file per item" --supersedes S-0001#2
# noted S-0001

fgraph show S-0001
# ...
#   decision  2026-11-22 UTC  keep one store  (superseded by S-0001#4)
```

A line of knowledge names the files it governs, with `--governs PATH` once per
file, on `fgraph note`. The path is kept as written from the top of the git work
tree, or as given outside one, and is not checked against the disk: a governed
file may be renamed or not yet written; `fgraph shortfall` lists a live standing line whose
governed path is gone (S-0246). `fgraph about` of the path lists the live
lines that are not open and govern it first, under `Governed by`, newest first, each with its kind, its
date, its ref, its text and its mark, then the items whose commits touched it.
`fgraph knowledge` and `fgraph show` list such a line as any other, and each line ends with the files it governs, as `(governs src/gate.py)`.
A path that no file on the disk and no id or term answers to is read as a path
when a line governs it, so a file not yet written is answered. Outside a git work
tree the lines that govern it are listed alone:

A line that governs a folder governs every file under it: `--governs src/pkg` and
`--governs src/pkg/` act alike, and `fgraph about src/pkg/module.py`, `fgraph about
src/pkg/sub/deep.py`, `fgraph about src/pkg/module.py --through` and `fgraph brief` of a work
item whose Task names a path under the folder list the line, `--through` with the terms
it is about; `src/pkgx/other.py` is not under `src/pkg`. The line is kept for a folder that the disk does not hold
as it is for a file, and governs the paths under it. The commit's judgement
(`fgraph complete`) reads the words of a Task and never a `--governs`:

```sh
fgraph note S-0001 --decision "the package holds no state" --governs src/pkg
fgraph about src/pkg/module.py
# Governed by
#   decision  2026-11-22 UTC  S-0001#1  the package holds no state  (standing)
```

```sh
fgraph note S-0001 --decision "the gate holds no state" --governs src/gate.py
fgraph about src/gate.py
# Governed by
#   decision  2026-11-22 UTC  S-0001#1  the gate holds no state
# S-0002  4f2a9c1  Hold the landing
#   T-0004  91be07d  Add the gate to the landing

fgraph knowledge --search "holds no state"
# 2026-11-22 UTC  decision  S-0001#1  the gate holds no state  (governs src/gate.py)
```

`fgraph note` keeps a finding, a decision or a deviation on a Risk as on a Story, and `fgraph
show` prints the line under Knowledge (S-0326). A progress line, `fgraph note R-0001 --progress TEXT`,
is kept on a Risk as on a Story (S-0320). `fgraph knowledge` lists the lines of every Risk, open, completed or removed, as it lists those of a
work item, its decision among them (S-0319, S-0325), with each filter of the command; `fgraph show
R-0001#1` prints a line of a Risk, and `fgraph place R-0001#1 --side project` sets its side.

### fgraph place

`fgraph place` places a line of knowledge on the side of the project or the side of the process. A line noted with no side is placed later with `fgraph place REF --side project` or
`fgraph place REF --side process`, REF a ref `fgraph knowledge` lists, in any spelling
of its id. The key `side` is written once into the table of that line, and its text, its
ref, its kind, its mark and every other line stay as noted: the one exception to a line
never being amended. It places a line of a Feature, of a work item in any state and one
a later line supersedes, and prints `placed S-0001#2 on process`; its commit reads
`fgraph: place S-0001#2 in the record`. Three refusals exit 2 and write nothing: a line
that holds a side, `S-0001#2 holds the side process already: a side is set once`; a ref
the record lacks, `S-0001#9 is no knowledge line of the record: fgraph knowledge lists
each line with its ref`; and another word than project or process, by the choices of the
option. fgraph mcp serves it as the tool place (S-0381):

```sh
fgraph place S-0001#2 --side process
# placed S-0001#2 on process

fgraph knowledge --side process
# 2026-11-22 UTC  finding  S-0001#2  keep one store  (side process)
```

### fgraph verify

`fgraph verify` records the answer to the criterion of a completed work item, run on `main`. A completed Story, Bug or Upkeep is closed on a question: does its criterion
hold on `main`? The run of the criterion is the agent's; `fgraph verify` keeps
the answer yes with what the run printed and the day, as one write and one
commit of the record, `fgraph: verify S-0001 in the record`. It is a fact of the
work item, not a knowledge line, and `fgraph show` lists it after the commit.
It takes a work item that is completed and holds no answer yet: one that is
not completed, a Spike, a Feature, a Task, a blank text, a second answer (a no
after a yes too) and a call with neither or both of `--yes` and `--no` exit 2
and write nothing.

```sh
fgraph verify S-0001 --yes "make check: all checks passed"
# verified S-0001

fgraph show S-0001
# S-0001  Add the show command to src/flowgraph/cli.py
#   bucket       completed
#   commit       def5678
#   verified     yes  2026-11-22 UTC  make check: all checks passed
# ...
```

A no moves nothing backwards: the work item stays Completed, keeps the answer
no, and the same write adds a Bug in Backlog that amends it, under the next Bug
id. The Bug observes what the run printed and expects the Then of a Story or an
Upkeep, or the expected of a Bug; its title is built from that of the work
item. Under a Feature that is not completed the Bug joins it, else it stands
alone. Both files are one commit, `fgraph: verify S-0001 no and add B-0001 in
the record`, and a failure in between writes neither.

```sh
fgraph verify S-0001 --no "status listed no reason"
# verified S-0001 no
# added B-0001 amending S-0001

fgraph show B-0001
# B-0001  No at the verify of S-0001: Add the show command to src/flowgraph/cli.py
#   bucket       backlog
#   amends       S-0001
#   observed     status listed no reason
#   expected     the item is shown
# Tasks (0)

fgraph show S-0001
# S-0001  Add the show command to src/flowgraph/cli.py
#   bucket       completed
#   amended by   B-0001
#   commit       def5678
#   verified     no  2026-11-22 UTC  status listed no reason
# ...
```

A no on a Story stated in invariants (`--invariant`) keeps the answer no and
files a Bug that amends the Story: its observed is the text, its expected the
invariants one per line in their order, its steps the When, seen on the commit the Story landed at.
It prints the Bug after the answer and exits 0:

```sh
fgraph verify S-0002 --no "status listed no reason"
# verified S-0002 no
# added B-0002 amending S-0002
```

A no on a Story stated in cases (`--case`) files a Bug that amends the Story the
same way: its expected is each case as `input => output`, one a line, and the
verify exits 0.

### fgraph knowledge

`fgraph knowledge` lists the lines of every work item and every Feature of the
record, the last noted first, each with its date, its kind, the ref of the line
and its text: the id of its item, `#` and its place among the lines of that
item, counted from 1 in the order noted, as `S-0001#2`. `--kind` narrows the list to `finding`, `decision` or `deviation`;
another word exits 2 naming the three. `fgraph knowledge --live` lists the live
lines alone, those no later line supersedes, a line with no mark among them; it is
the list to read at the start of a session, and `fgraph context` is the command a
hook runs. `fgraph knowledge --search TEXT` narrows
the list to the lines whose text holds the text, whatever the case of either,
as a part of a word too. `--kind`, `--about` and `--search` narrow the same
list, a line being listed when it meets each one given. Only the text of the
line is searched, as it is listed (the decision of a Spike with its answer),
not the title or the id of its item, its kind or the terms it is about. With
no such line it prints one line and exits 0; a blank text exits 2. The decision
of a completed Spike is kept as a standing knowledge line of its own, with a ref
`Q-0001#N`, noted at the time the Spike was completed, and is listed under it. A Spike
completed before this keeps no ref: its decision is listed among the decisions at that time,
under the id of the Spike, and stays kept on the Spike.
A record with no line prints one line saying so.

`fgraph knowledge --mark standing` and `--mark open` list the lines of that mark alone, in
text or JSON, the one option as `fgraph note --mark`; another word exits 2 naming the two
marks. It narrows with `--kind`, `--about`, `--search`, `--live` and `--unreached`, a line
being listed when it meets each one given, and the supersede is read over every line before
it narrows: `--live --mark standing` lists the live standing lines. With no such line it
prints one line naming the mark and exits 0, as `no live standing knowledge lines in the
record`; `--unreached --mark open` lists none, its lines being standing.

```sh
fgraph knowledge --live --mark standing
# 2026-11-24 UTC  decision  S-0001#2  keep one file per item  (standing)
```

`fgraph knowledge --side project` lists the lines noted on the side of the project alone and
`--side process` those of the other side, in text or JSON, the one option as `fgraph note --side`;
a line placed on no side is in neither list, never guessed, and another word exits 2 naming
`project` and `process`. It narrows with `--kind`, `--about`, `--search`, `--live` and `--mark`,
the supersede being read over every line before it narrows. With no such line it prints one
line naming the side and exits 0, as `no project knowledge lines in the record`; `--unreached`
ignores it.

```sh
fgraph knowledge --side project
# 2026-11-22 UTC  finding  S-0001#3  TEXT  (side project)

fgraph knowledge --side process
# no process knowledge lines in the record
```

`fgraph knowledge --unplaced` lists the lines placed on no side alone, in text or JSON, with
`"side": null` in each JSON line, the lines `fgraph place` has yet to place; it narrows as
`--side` does, and with `--side` beside it the command exits 2 with the line `--unplaced is
listed alone: not with --side, which lists one side`, listing nothing. With no such line it
prints `no unplaced knowledge lines in the record` and exits 0; `--unreached` ignores it.

```sh
fgraph knowledge --unplaced
# 2026-11-24 UTC  finding  S-0001#3  the line has no side
```

`fgraph knowledge --unreached` lists the live standing lines of completed or removed work
items and Features that govern no file and are about no term, the lines no query of
`fgraph about` reaches, in the format of `--live`. A decision about a pending item is
reached through its item (`fgraph show`, `fgraph brief`) and ends when the item lands,
so a line whose item is still in Backlog or in progress is left out; a Feature is pending
by its own bucket. `fgraph shortfall` lists the same kind of line for every bucket, as
`standing-line-no-file-no-term` (S-0245). `--kind` and `--search` narrow it. With no such line it prints one line
and exits 0. To hold the list at zero, note a line again whole, with `--governs` or
`--about` and `--supersedes REF`, since a line is never amended, but for its side, set once
by fgraph place. `fgraph context` lists
them among its standing lines, as any live standing line:

```sh
fgraph knowledge --unreached
# 2026-11-24 UTC  decision  U-0035#3  the review found no rule  (standing)

fgraph knowledge --unreached
# no unreached live standing lines in the record
```

The other examples of the list:

```sh
fgraph knowledge
# 2026-11-24 UTC  deviation  S-0001#3  the second Task was dropped
# 2026-11-23 UTC  decision  Q-0001  one file per work item (answer yes)
# 2026-11-22 UTC  decision  F-0001#1  the budget is agreed
# 2026-11-22 UTC  decision  S-0001#2  keep one store
# 2026-11-22 UTC  finding  S-0001#1  the file holds the lines in the order noted

fgraph knowledge --kind decision
# 2026-11-23 UTC  decision  Q-0001  one file per work item (answer yes)
# 2026-11-22 UTC  decision  F-0001#1  the budget is agreed
# 2026-11-22 UTC  decision  S-0001#2  keep one store

fgraph knowledge --kind finding
# 2026-11-22 UTC  finding  S-0001#1  the file holds the lines in the order noted

fgraph knowledge --live
# after: fgraph note S-0001 --decision "keep one file per item" --supersedes S-0001#2
# 2026-11-24 UTC  decision  S-0001#4  keep one file per item
# 2026-11-24 UTC  deviation  S-0001#3  the second Task was dropped
# 2026-11-23 UTC  decision  Q-0001  one file per work item (answer yes)
# 2026-11-22 UTC  decision  F-0001#1  the budget is agreed
# 2026-11-22 UTC  finding  S-0001#1  the file holds the lines in the order noted

fgraph knowledge --search STORE
# 2026-11-22 UTC  decision  S-0001#2  keep one store

fgraph knowledge --search budget --kind finding
# no finding lines holding 'budget' in the record
```

`fgraph knowledge --format json` prints the same lines as one JSON document another tool reads, each with its ref, its kind, its time, its item, its text, its mark, its terms, the files it governs and the refs it supersedes, keys sorted and null for nothing, the same bytes on two runs; the filters narrow it as they narrow the text; text stays the default; another word is refused naming both, exit 2:

```sh
fgraph knowledge --kind decision --format json
# {
#   "lines": [
#     {
#       "about": [], ...
fgraph knowledge --format xml
# fgraph: error: --format 'xml' is not text or json, the two formats of knowledge
```

### fgraph show

`fgraph show` prints one item, one line of knowledge or one term whole. The steps of done of a completed work item end the text of `fgraph show` under
`Done`, and its JSON holds them under `done`, `null` until the work item is
completed: the six steps
merged, tests, record, tagged, pushed, installed, each `yes`, `no` or `off`. Merged is `yes` with the commit when `main` holds it; tests is `off` with no
`development.gate`, `yes` with the gate in the mode branch and `no` in the mode
trunk; record is `yes` when every Task is completed or removed, one at least
completed, and `fgraph verify` answered yes (a Spike takes no answer); tagged is
`yes` with the first `v*` tag that holds the commit; pushed is `off` under
`delivery.push = false`, else `yes` when the ref `main` tracks holds the commit;
installed is `off` with `delivery.install` unset, else `yes` when the work item
holds the progress line `installed: COMMAND` (read under `delivery.install_at`
`landing-and-release` alone, the default), or the first `v*` tag that holds its
commit has `.fgraph/releases/TAG.toml`. The show writes nothing. What the
answers do not prove: tests is read from the gate of the configuration as it is now,
not from a run, and pushed from the last fetch or push, with no call to the
network:

```sh
fgraph show S-0001
# ...
# Done
#   merged     yes  3e9ae5c
#   tests      yes  make check
#   record     yes  1 completed, 0 open, verified yes
#   tagged     no
#   pushed     off
#   installed  off
```

A work item that has a counterpart in the tracker keeps its external name, the
name the tracker gave the counterpart, as the key `external_name` of its file,
beside its id. Every move keeps it, and `fgraph amend --external-name` alone replaces it
or takes it back. `fgraph show` lists it after the bucket,
only when there is one, and `fgraph show --format json` holds `external_name`,
the name or `null`:

```sh
fgraph show S-0001          # the line: external name AB#7
```

`fgraph show` of a work item, a Feature or a term takes `--format json` too, and prints
what its text lists as one JSON document, keys sorted and `null` for nothing, the same
bytes on two runs; `text` stays the default; another word is refused naming both, exit 2.
A ref of a knowledge line, as `S-0001#1` (any spelling of its id), takes `--format json` too:
the keys of a line of `fgraph knowledge --format json` with `superseded_by`, the refs that
supersede it. `fgraph about REF` without `--through` is not changed and still exits 2.
Every key is listed in `docs/domain-model.md`, section Show as JSON:

```sh
fgraph show S-0001 --format json
# {
#   "about": [
#   ...
fgraph show S-0001 --format xml
# fgraph: error: --format 'xml' is not text or json, the two formats of show
```

Once a work item under a Feature names a criterion of it, `fgraph show` of the
Feature numbers its criteria and lists them as met k of n, each with the work
items that realize it. A criterion is met when one of them is completed; a
removed one is not listed. A Feature none of whose work items names a criterion
is listed as before, `Criteria (2)` and its criteria alone, since the link is
optional. With S-0001, completed, realizing the first criterion:

```sh
fgraph show F-0001
# F-0001  Raise the kinds of work a project tracks with fgraph from 1 to 5
#   bucket       in-progress
# Criteria (2), met 1 of 2
#   1  met      a developer sees every work item of the project by bucket  S-0001
#   2  not met  a developer adds every kind of work  S-0002
# Work items (2)
#   S-0001  Raise the Stories fgraph lists under Backlog from 0 to 1  completed
#   S-0002  Raise the kinds of work item fgraph adds from 1 to 2  backlog
```

### fgraph about

`fgraph about` lists every link of an item in one view, each relation under a
heading with its count and each linked item on a line of its id, its bucket and
its title. A work item with a Feature, a work item it depends on, one filed
during it and a term:

```sh
fgraph about S-0002
# S-0002  Hold the landing
#   feature (1)
#     F-0001  in-progress  Land work safely
#   depends on (1)
#     S-0001  completed  Run the gate
#   filed here (1)
#     S-0003  backlog  Name the lane of a landing
#   terms (1)
#     gate  a check every deliverable passes before it lands
```

`fgraph about` takes a Risk as any work item (S-0325): its Feature, what it depends on, the item it was
filed during and the Bugs and Stories filed during it, its terms and its lines are listed as above.
`fgraph about F-0001` lists the Risks under the Feature under `risks (n)` after its `work items (n)`, each
as its id, its bucket and its title, and `fgraph about` of a Story, a Bug or any item lists a Risk that
depends on it under `depended on by` and one filed during it under `filed here`.

`fgraph about` of a term walks the terms above it, each it is part of or a kind
of, and those above them. It lists the term with its meaning and relations, then the
items and the lines about it and about every term above it; one reached through
another term is marked `(via TERM)`, a line reads `kind  day  ref  text`, then its mark,
its terms and its files, and each is listed once, under the nearest term. With `lane`
part of `gate`, a line about `gate` shows in the about of `lane`, and none of `lane`
in that of `gate`:

```sh
fgraph about lane
# lane
#   means  a gate of one work item
#   part of  gate
#   added  2026-11-22 UTC
#   items  S-0001  (via gate)
#   knowledge
#     decision  2026-11-22 UTC  S-0001#1  a gate checks every deliverable  (standing)  (via gate)
```

`fgraph about` of a term ends with the files it carries, `files (N)`, one line
of a path and, in parentheses, the completed work items about the term that
changed it. Nothing is written for it: the answer is inferred from git, the
files the commit of each completed work item about the term, and those of its
Tasks, changed. Only the items directly about the term count, not those about
the terms above it. It is coarse: every file of a work item about two terms is
carried by both. Outside a git work tree the term carries no file and `about`
does not refuse; `--format json` holds `files` as a list of `path` and `items`,
`[]` for none.

```sh
fgraph about shipment
# shipment
#   means  a parcel on its way
#   items  S-0001
#   files (1)
#     src/freight/shipment.py  (S-0001)
```

`fgraph about` of a term ends with its model, `model (N)`, the types of the
modules named after it, with their bases and fields. A term is matched to a
module or a package by the name rule `fgraph shortfall` uses: the names are
compared in lowercase, a hyphen read as an underscore, one trailing `s` dropped,
so `purchase-order` matches `purchase_order.py` and `orders.py` matches `order`.
A file whose stem matches is read; a folder whose name matches is a package,
read whole at any depth; a name that starts with `_` or `.` is skipped. A type
is a class defined at the top level of a module, its bases the positional bases
of its class line as written, its fields the annotated names of its class body
(`total: int`, `total: int = 0`). The model is read from the code each time and
nothing is stored. The text prints the section only for a model that is not
empty, one line of a type with its bases and its path and one of each field under
it; `--format json` holds `model` as a list of `path` and `types`, each type a
`name`, its `bases`, its `fields` and its `members`, each field a `name` and an
`annotation`, each member a `name` and a `value`, `[]` for none. The tool `about`
of `fgraph mcp` answers the same JSON.

An Enum lists its members. A class is an Enum when a base is `Enum`, `StrEnum`,
`IntEnum`, `Flag` or `IntFlag`, written bare or as `enum.X`, or under the name the
module imports it as from `enum`, or when a base is an Enum of the same module
above it. Each member is a plain assignment in its body whose name does not start
with `_`; the text prints it as `NAME = value` under its type, before its fields,
the value as Python writes a literal (`'high'`), and the name alone when the value
is no literal, such as `-1` or `auto()`. The JSON holds it as a `name` and a
`value`, the value null for no literal. Left out: an Enum imported from another
module, the call form `Enum("Color", ...)`, `import enum as e`, and a metaclass
keyword.

```sh
fgraph about order
# order
#   means  a request to buy
#   model (2)
#     Entity  src/shop/order.py
#     Order(Entity)  src/shop/order.py
#       total: int
#       lines: list[Line]
```

A term that is part of another is also read from the modules of its part-of
ancestors, nearest first, to any depth (a kind of is not followed). Only the
types named after the term are listed, by the name rule above, never the other
types of the whole. Each such line of the text ends "(via WHOLE)", the whole the
module is named after, and each entry of `model` in the JSON holds `via`, null
for the module of the term itself. A part with a module of its own lists that
module first. A part whose type is in no module of its wholes prints no model.
The path is read from the root of the repository, under `src/`:

```sh
fgraph about order-line
# order-line
#   means  one item of an order
#   model (1)
#     OrderLine  src/order.py  (via order)
#       quantity: int
```

A module that is not valid Python is left out of the model and named on the
error stream, the exit status staying 0:

```text
fgraph: warning: src/shop/order.py is not valid Python: left out of the model of order
```

`fgraph about` of a work item ends with the types its commits changed, read from
git and the code, nothing stored (S-0329). They are the net of its Task commits,
or of the commit of the work item where no Task has one: per Python file under
`src/`, the text before the first commit that touched it against the text after
the last, so a type changed and changed back is not listed and a type added then
changed is listed as added. A type is listed `added`, `changed` or `removed`,
with its path and, for a changed one, its detail: `+ total: int`, `- total: int`,
`+ base Entity` or, of an Enum, `+ member LOW = 'low'`. Each term comes with its
types, then `no term` with the types no term covers; a file is matched to a term
by the name rule above, and a type that two terms match is listed under both.
The read is of git alone and takes three git commands however many the commits;
the net orders the commits by their committer time, ties by the order of the
Tasks, and reads no ancestry.

```sh
fgraph about S-0001
# S-0001  Ship an order
#   types (2)
#     order
#       Order  src/shop/order.py  changed  + total: int
#     no term
#       Parcel  src/shop/shipping.py  added
```

A work item whose commits changed no type prints `types  none changed`:

```text
  types  none changed
```

A work item with no commit prints no types line, and a Feature none. With
`--format json` a work item holds the key `types`, null for no commit and `[]`
for none changed, else a list of objects of `term` (null for no term), `name`,
`path`, `change` and `detail`; a Feature has no such key. A file that is not valid
Python is skipped and named on the error stream, the exit status staying 0:

```text
fgraph: warning: src/shop/order.py is not valid Python: left out of the types of S-0001
```

`fgraph about` of the path of a file lists the completed work items and Tasks
whose commits changed it, newest first, each on a line of its id, its commit and
its title, a Task under its work item. Nothing is stored for a file: the answer
is read from git, by the commit each completed item names. The path is taken from
the directory fgraph runs in. A work item that only a Task of it touched shows `-`
for its commit. After them it lists `terms (N)`, one line of a term name and, in
parentheses, the work items about it that touched the file, read from those items
and nothing else (S-0233); it is as coarse as the files of a term, and
`--format json` holds `terms` as a list of `name` and `items`, `[]` for none.
With two work items that touched `src/gate.py`:

```sh
fgraph about src/gate.py
# S-0002  4f2a9c1  Hold the landing
#   T-0004  91be07d  Add the gate to the landing
# S-0001  c03d5e8  Run the gate
```

A file a later commit deleted is answered the same: the text is read as a path when a
commit of the history of HEAD changed a file at that path from the top of the work tree,
so the items whose commits touched it are listed after it is gone. A path with a slash
that no commit and no line knows is answered as a file no commit touched, exit 0; a
pattern, a directory and a dotted name with no slash are refused as before, and so is
a mistyped id.

```sh
git rm --quiet src/gate.py
git commit --quiet --message "chore: drop the gate"
fgraph about src/gate.py
# S-0002  4f2a9c1  Hold the landing
#   T-0004  91be07d  Add the gate to the landing
# S-0001  c03d5e8  Run the gate
```

`fgraph about` of a work item or a Feature lists each of its knowledge lines that a later
line supersedes with `(superseded by REF)` at its end, and `superseded_by`, a list of refs
(`[]` for a live line), in its JSON line.

`fgraph about` of an item, a term or a file takes `--format json` too and prints its
links as one JSON document, each relation under its key with `[]` for none, keys
sorted and null for nothing, the same bytes on two runs; text stays the default;
another word is refused naming both, exit 2:

```sh
fgraph about S-0002 --format json
# {
#   "amended_by": [],
#   "amends": [],
#   "depended_on_by": [],
#   ...
fgraph about S-0002 --format xml
# fgraph: error: --format 'xml' is not text or json, the two formats of about
```

`fgraph about ID --through` lists in place of the links what is reached through
several edges; of a work item, every work item it waits for through depends on,
directly or through others, nearest first, each once, with its bucket, its title
and `(via ID)`, the work item whose depends on names it. A completed work item is
neither listed nor followed, since it holds nothing back; `--format json` prints
the same under `waits_for`; a Feature is refused, exit 2:

```sh
fgraph about S-0003 --through
# S-0003  the third title
#   waits for (2)
#     S-0002  backlog  the second title  (via S-0003)
#     S-0001  backlog  the first title  (via S-0002)
```

Of the ref of a knowledge line, as `S-0001#1` in any spelling of its id,
`fgraph about REF --through` lists what a superseded line touched: the lines that
supersede it under `superseded by`, the files it governs under `governs`, and under
`started on them` each started or blocked work item whose Tasks name one of those
files as a whole path, as the brief reads a path, with `(names PATH)`. A live line is
answered the same, with no `superseded by`; `--format json` prints the same, kind
`line`; a ref no line holds is refused, exit 2:

```sh
fgraph about S-0001#1 --through
# S-0001#1  the gate holds a state
#   superseded by (1)
#     S-0001#2  2026-01-01 UTC  the gate holds no state
#   governs (2)
#     src/gate.py
#     src/lane.py
#   started on them (1)
#     S-0002  in-progress  the second title  (names src/gate.py)
```

Of the path of a file, `fgraph about FILE --through` lists the rules that hold for a file:
under `Governed by` the live lines that govern it, those no later line supersedes
and no open line (a line of no mark stays), newest first, as `fgraph brief` lists them, and under `Terms` every term those lines
are about, then every term those are a kind of or part of, to any depth, nearest
first, each with its meaning and its edge, `(S-0001#2 about gate)` or
`(gate part of lane)`. The walk goes up, as `fgraph about` of a term walks. A file no live line governs is said so in one line, exit 0;
`--format json` prints the same under `governed_by` and `terms` (`from`, `meaning`,
`name`, `relation`); a word that is no id, no ref, no term and no file is refused, exit 2:

```sh
fgraph about src/gate.py --through
# Governed by
#   decision  2026-01-01 UTC  S-0001  the gate holds no state
# Terms
#   gate  a check before a landing  (S-0001#2 about gate)
#   lane  a path of work at one time  (gate part of lane)
```

Of a term, `fgraph about TERM --domains` lists each domain of the regions that hold a home of the
term (S-0387). The regions are the folders `about.regions` lists, `src` while it is not set
(S-0395): `fgraph config set about.regions "handbook, lib"` reads those two folders of the
repository root as `src/` is read, with the files git does not ignore, `fgraph config show` lists
the key as `about.regions = "src"` until it is set, and a region that is no folder directly under
the repository root, or a folder of ignored files alone, is refused with exit 2, the key left
unwritten. A number prefix of a folder or a file, as `10_`, `43-` or `01.`, is dropped before its
name is matched to a term, so `10_order` is a home of `order`; a region folder named after the
term is itself the home. Where no region holds a file the listing is one line, `no region: no file
in src/ (about.regions lists the regions)`, with exit 0. The tool config_set of fgraph mcp sets
the key. The key `about.exclude` leaves paths out (S-0402): `fgraph config set about.exclude
"src/shop/plumbing, src/shop/legacy.py"` takes paths from the repository root separated by
commas, each a file or a folder at any depth, and what is under one is read by neither this
listing, of a term or with none, nor `fgraph shortfall`; `fgraph config show` lists it as
`about.exclude = none` until it is set and `fgraph config unset about.exclude` clears it. A path
that names no file and no folder yet, in a folder that is there, is set, and one line follows the
set line, `src/shop/helpers names no file or folder yet: it is left out once it is there`, so a
package is excluded before the work item that adds it lands. A path whose folder names nothing
either is refused, exit 2, with the line `about.exclude is "nowhere/deep": nowhere/deep is no file
or folder of the repository, and neither is the folder it would be in`, and so is a path outside
the repository, with `about.exclude is "../x": ../x is no file or folder of the repository`, the
root itself, a lone slash or a lone dot, among them; the key is left unwritten. The tools
config_set and config_unset of fgraph mcp refuse the key as the developer's to set and to clear,
since the gate reads it through `fgraph shortfall --since`. A domain is a package under a region
at any depth, told from the files
git tracks: the package that holds the home, and a folder named after the term is its own domain;
a loose module of the top package, the one folder of a region when it holds only one, is its own
domain, printed as the path of its file. A home is a `.py` file or a folder named after the
term by the name rule of `fgraph shortfall`, and the shape the term has there is the class named
after it with its fields in their order, the members of an Enum in their place. The listing opens
with the term and its meaning, then `domains (N)` and one block a domain: its path, the home, and
the classes; a home that defines no class named after the term says so and lists by name the
classes it defines, the first 10 and one line, `N more classes`. Under the block of a domain that
holds a class named after the term, a line `states` names each move, a public function of the
domain that takes a type of the term and returns a kin type of it, the term in its next state, one
line a move with the type it takes and the type it returns, `packed  Order -> PackedOrder`
(S-0389, S-0393, Q-0033#2), and a line `updates` names a function that returns the type it takes,
`renamed  Order`. A move changes nothing: it returns the term in its next state, whether a command
or the loader of a file builds it. Under a move a line `run by` names each command that runs it,
with the folder that holds it, as `run by  pack_order  src/shipping`: a command is a public
function of any file under `src/`, in any domain, that calls the move, by its name taken through a
from-import of its module or by the attribute of a module or package a from-import names, or that
reaches the move through a private function or through another move, and that returns no state,
no type of the family of any term (S-0394); the walk goes up from the move through its callers,
passes a private function and a function that returns a state, as a loader or a move, to what
calls it, and stops at the first public function that returns no state, which is the command, so
what calls the command is not named; a call whose value is thrown away of the move itself or of a
function that returns a state, as a check that only refuses, or only compared, as
`made(x) is not None`, leads nowhere, but a call that stands as a statement of a private function
that returns no state, a helper that acts by its effects, leads up to its caller, which is the
command when it returns no state (B-0253), and a move no command reaches has no line. The
first 3 commands of a move are listed and the rest are one line, `N more commands`. A type of the
term is a class named after it; a kin type is a class of the domain that shares a base of the
domain with it or is joined with it in an alias union, the union itself too. The functions are
those of the files of a folder home, of the package of a file home, and of the file of a loose
module; a function that takes no such type, as a constructor, and a private one are in neither,
methods of a class are not read, and a domain with none says `no other state`. The first 10
of each are listed and the rest are one line, `N more states` or `N more updates`.
After them a line `relates` names, per other term of the vocabulary that has a home, each public
function of the domain whose signature names a type of the term and a type of the other term,
with the types it takes and returns, `billed  Order -> Invoice` (S-0390, Q-0033#2), and the count
of the names the domain imports from the homes of the other term, `order  2 names imported`; a
term whose functions name no type of another term says `relates to no other term`. A type of a
term for this line is a class of its family, as above, or a class of its home whose name holds the
word of the term, as `OrderId`. A name in a signature is resolved to its domain through the
imports of its module, a name the module defines being the domain's own, and a name nothing
accounts for is left out of the line and counted in one line, `N names not resolved to a domain:
left out`. For a term that a function of another domain names together with a type of a term that
domain holds, a line `related by DOMAIN` names that domain and the functions, under the block of
the domain of the term, and the term has no line `relates` of its own for it. The first 10 other
terms are listed with their first 5 functions, and the rest are one line, `N more terms` or `N more
functions`.
A relation held in data is listed with them (S-0397, S-0390): a field of a class of the home of a
term, a class of its family or one whose name holds its word, whose annotation names a type of
another term of the vocabulary, as `invoice: InvoiceId` of an `Order`, is a line `Order.invoice:
InvoiceId` under the line of that other term, after its functions, and under `related by DOMAIN` of
the other term, with the same line. Where several classes of the term hold a field of one name and
one annotation, the field is one line in place of one line a class, `invoice: InvoiceId  in 3
classes` for the `Order`, `PackedOrder` and `SentOrder` that each hold it (S-0400); a field of one
name with two annotations is two lines. A type is found inside a tuple, a list, an optional, a dict
and a union, as `tuple[InvoiceId, ...]` or `InvoiceId | None`; a field typed `str`, a primitive, a type
no term names and the type of the term itself list nothing, and so do a quoted name, a module
attribute, a method and a field of a class that is no type of the term. Two terms that a function and a
field both relate are one line of the term, with the functions then the fields under it. The first 5
field lines of a term are listed and the rest are one line, `N more fields`, the fold counting the
lines printed, not the fields.
A name that more than half the
packages of the region hold as a file, with no class named after it in any, is read as a role of
a package and left out, with one line that says so, exit 0; where one package does hold a class
named after the term, that domain is listed and the others are counted in one line. A file that is
not valid Python is listed with no class and warned of on the error stream, as `fgraph about TERM`
warns. Domains are sorted by
path, the first 10 are listed and the rest are one line, `N more domains`. A term with no home in
any domain is one line, exit 0. The names are never merged: two domains with one class name stay
two blocks, and after the blocks two lines are told, and nothing is merged: one line, `Order has 2
shapes: in src/billing and in src/shipping`, when the class named after the term has different
field names, in any order, in its domains, and one line a match, `the shape of Order in
src/shipping is that of Parcel in src/returns`, when the field names of its class in a domain are
those of a class of another name in another domain, read across every Python file git tracks
under `src/`; a class with fewer than 2 fields never shares a shape, and neither line is printed
when the domains agree and no other name shares the shape. The first 10 matches are listed and the
rest are one line, `N more shapes held under another name`. It stores nothing and stops no
landing. An id that is no term, a term the record does
not hold and a record in no git work tree are refused, exit 2, as is `--through` beside it. Without
the flag the command prints what it prints. `--format json` prints `kind` (`domains`), `name`,
`meaning`, `count`, `folded`, `role`, `shapes` (`differ`, `shared`, `shared_folded`) and `domains`
(`path`, `actions`, null or `moves` and `updates` each with `actions` and `folded`, a move with
`run_by`, the `name` and the `domain` of each command, empty for none, `relations`, null
or `relates` (`term`, `imports`, `functions`, `folded`, `fields` and `fields_folded`, a field with
`path`, `class`, `name` and `annotation`), `relates_folded`, `related_by` (`domain`, `functions`,
`folded`, `fields`, `fields_folded`), `related_by_folded` and `left_out`, `homes` with
`path`, `defined` and `types`). The tool
`about` of `fgraph mcp` takes `domains` true for the same JSON:

```sh
fgraph about order --domains
# order
#   means  what a customer buys
#   domains (2)
#     src/billing
#       home  src/billing/order.py
#         Order
#           total: int
#           paid: bool
#       no other state
#       relates to no other term
#     src/shipping
#       home  src/shipping/order.py
#         Order
#           address: str
#           total: int
#       no other state
#       relates to no other term
#   Order has 2 shapes: in src/billing and in src/shipping
fgraph about shipment --domains
# shipment
#   means  what leaves the warehouse
#   domains (1)
#     src/shipping
#       home  src/shipping/shipment.py
#         Shipment
#           total: int
#       states
#         packed  Shipment -> PackedShipment
#           run by  pack_shipment  src/shipping
#         sent  PackedShipment -> SentShipment
#           run by  send_parcel  src/desk
#       relates to no other term
fgraph about invoice --domains
# no domain of src/ holds a home of the term invoice
fgraph about type --domains
# type
#   means  a kind of thing
#   type is a file in 4 of the 5 packages with no class named after it in any: read as a role of a package and left out
```

With a package `src/order` whose module holds `class OrderId`, and `class Order` with the fields `id:
OrderId`, `invoice: InvoiceId` and `note: str`, and a package `src/invoice` with `InvoiceId` and
`Invoice`, where no function names a type of both, the field `invoice` is the relation:

```sh
fgraph about order --domains
# order
#   means  what a customer buys
#   domains (1)
#     src/order
#       home  src/order/
#         Order  src/order/order.py
#           id: OrderId
#           invoice: InvoiceId
#           note: str
#       no other state
#       relates
#         invoice  1 name imported
#           Order.invoice: InvoiceId
fgraph about invoice --domains
# invoice
#   means  what is billed
#   domains (1)
#     src/invoice
#       home  src/invoice/
#         Invoice  src/invoice/invoice.py
#           id: InvoiceId
#       no other state
#       related by  src/order
#         Order.invoice: InvoiceId
```

A folder of text files is read too (S-0396, Q-0033#2). A folder of a region named after the term by
the same rule, with a number prefix dropped, that holds a `.tex` file at any depth is a domain of the
term, the outermost one only: a folder inside it, as its figures, is no second domain, and its
files are read as the folder's. Its home is the folder, `home  handbook/10_order/`, and its block
lists, in place of a class, its headings, `\chapter`, `\section` and `\subsection`, starred or with a
`[short]` title, then its labels, `\label`, each in the order they stand over its `.tex` files in
path order, the first 10 of each and one line, `N more headings` or `N more labels`; a
`\paragraph` and a `\subsubsection` are no heading, a heading or a label after a `%` that is not
escaped is not listed, a `.tex` file git ignores is not read, and a folder with neither says `no
heading and no label`. A folder of text files has no `states` line, and a folder that holds `.py`
files too is one domain that shows its headings and labels and then the classes of its Python
files. A repository whose regions hold no `.tex` file prints what it printed. In the JSON each home
has the first 10 `headings` and `labels`, empty for a folder of Python alone, and
`headings_folded` and `labels_folded`.

A folder of text files relates to another by a reference or an input (S-0391, Q-0033#2). A
reference is `\ref`, `\eqref`, `\autoref`, `\cref` or `\Cref`, a comma list as `\cref{a,b}` split;
it relates the folder that holds it to the domain folder that holds the `\label` of that name. An
input is `\input` or `\include`: its target is read as a `.tex` file by its path from the
repository root, then relative to the file that holds it, then by a file stem that is unique among
the `.tex` files of the regions, and a target with a macro in it, or one that resolves to no file,
is skipped. A comment is stripped first. Only a folder that is a domain of a term of the vocabulary
is related, so a label of any other folder and a label nobody defines are left out, and a
reference or an input into the same domain, a folder inside it included, is no relation. Under the
block of the domain a line `relates` has a line a term, with the count of the labels it refers and
of the files it inputs, `order  1 label referred, 1 input`, then one line a label and
`input  PATH` a file; a line `related by FOLDER` names each folder that refers to a label of this
domain or inputs one of its files, with those labels and files. The first 10 terms, folders,
labels and inputs of each list are shown and the rest are one line, `N more terms referred`, `N
more folders refer to it`, `N more labels` or `N more inputs`. A folder that holds `.py` files and a
class named after the term has one `relates` line, the terms its functions relate first, as
`order  2 names imported`, then those it refers, and its `related by` lines of the Python before
those of the text; `relates to no other term` is said when neither relates. A folder of text with
no reference and no input prints no line. In the JSON each domain has `references`, with `relates`
(`term`, `labels`, `labels_folded`, `inputs`, `inputs_folded`), `relates_folded`, `related_by`
(`domain` and the same lists) and `related_by_folded`, every list empty for a domain with none.
For `fgraph config set about.regions "handbook, lib"` on a repository of text, a folder `handbook`
that holds `10_order` and `20_invoice`, whose file refers to the label of `10_order`, and a package
`lib/shop` with a module `order.py`:

```sh
fgraph about order --domains
# order
#   means  what a customer asks for
#   domains (2)
#     handbook/10_order
#       home  handbook/10_order/
#         headings
#           Order
#         labels
#           sec:order
#       related by  handbook/20_invoice
#         sec:order
#     lib/shop/order.py
#       home  lib/shop/order.py
#         Order
#           id: str
#           total: int
#       no other state
#       relates to no other term
fgraph about invoice --domains
# invoice
#   means  what a customer is asked to pay
#   domains (1)
#     handbook/20_invoice
#       home  handbook/20_invoice/
#         headings
#           Invoice
#         labels
#           sec:invoice
#       relates
#         order  1 label referred
#           sec:order
```

With no term, `fgraph about --domains` starts from the code, not from a term (S-0398): it lists each
shape that two or more domains of the regions hold under different names, a term or not. The shape
is the set of the field names of a class, as above, so a class of fewer than 2 fields has none, and
only a public class is read. The listing opens with `shapes under different names (N)`, then one
block a shape: its field names in the order of their names with `(N domains)`, and under it each
class that holds it, its name, its domain and its file, with `type of TERM` after them when the class
is a type of a term of the vocabulary. The shapes held by most domains come first, then by field
names, the first 10 are listed and the rest are one line, `N more shapes`, and the first 5 classes
of a shape are listed and the rest are one line, `N more classes`. A shape one domain alone holds,
two classes of one domain that share one, and a shape whose classes all bear one name are not
listed, and nothing is merged. A repository with no such shape prints one line, `no two domains of
src/ hold a shape under different names`, exit 0. With no term and no flag the command is refused by
its own parser, as before, with the line `fgraph about: error: the following arguments are required:
ID` under the usage of `fgraph about`, exit 2. `--format json` prints `kind` (`shapes`),
`count`, `folded` and `shapes` (`fields`, `domains`, `classes` with `name`, `domain`, `path` and
`terms`, and `classes_folded`). The tool `about` of `fgraph mcp` takes `id` as `[]` and `domains`
true for the same JSON. For a class `Invoice` of `src/billing` that is a type of the term `invoice`
and a class `Slip` of `src/shipping` with the fields `id` and `total`:

```sh
fgraph about --domains
# shapes under different names (1)
#   id, total  (2 domains)
#     Invoice  src/billing  src/billing/invoice.py  type of invoice
#     Slip  src/shipping  src/shipping/slip.py
```

Of a term, `fgraph about TERM --through` lists, of a term, the live lines that are not open
about it and about each term it is a kind of or part of, to any depth, newest first, each with the
files it governs `(governs PATH)`, under `Terms` the terms above it with their edges, and under
`Work items` each work item not completed (backlog, started or blocked) that is about the term
itself or whose Tasks name a file those lines govern, with `(about TERM)` or `(names PATH)`. A
term no live line is about is said so in one line, exit 0. `--format json` prints `governed_by`,
`items` (`bucket`, `id`, `title`, `via`), `kind` (`term`), `name` and `terms` (`from`, `meaning`,
`name`, `relation`). The walk goes up; several ids read a term down, as below:

```sh
fgraph about gate --through
# Governed by
#   decision  2026-01-01 UTC  S-0001#2  the gate holds no state  (governs src/gate.py)
# Terms
#   lane  a path of work at one time  (gate part of lane)
# Work items
#   S-0002  backlog  the backlog title  (about gate)
```

`fgraph about ID... --through` takes several ids and answers once, so a plan of several
files and terms reads the rules that bind it in one call. An id is a term of the record, or
a path: a file or a folder of the work tree, a path a line governs, or any text with a slash.
It lists each live line that is not open once, newest first, a line of no mark as well as a
standing one: a path gives the lines
that govern it or a folder above it, never those of the files inside a folder; a term gives
the lines about it and about the terms above it, as `fgraph about TERM --through` walks them. Each is
printed under `Governed by` as `fgraph knowledge` prints it: its day, kind, ref and text, then
its mark, the terms it is about and the paths it governs; where there is none, one line says
so. Under `Terms` come the terms those lines reach, each with its meaning, then the paths asked that
the work tree does not hold under `Not in the repository`, a path a plan will make; the open
lines stay with `fgraph knowledge --mark open`. `--format json` prints the same under
`governed_by`, `terms`, `ids`, `missing` and `kind` `several`, with no `touched_by`. A text
that is no term and no path, a ref, the id of an item and a path outside the repository are
refused, exit 2, with nothing printed, and so are several ids without `--through`. The tool
`about` of `fgraph mcp` takes `id` as a list of ids and answers with this JSON:

```sh
fgraph about src/gate.py lane src/new.py --through
# Governed by
#   2026-01-01 UTC  decision  S-0001#2  the gate holds no state  (standing)  (about gate)  (governs src/gate.py)
# Terms
#   gate  a check before a landing  (S-0001#2 about gate)
#   lane  a path of work at one time  (gate part of lane)
# Not in the repository
#   src/new.py
```

A workflow is read as its activities in order, each with who does it (S-0346). From an empty
record, the workflow order-to-cash, its activities place-order, pay-order and ship-order, and the
actors customer and warehouse are recorded by these commands, in the order they are typed:

```sh
fgraph add term order-to-cash --means "the steps from an order to its shipping"
fgraph add term place-order --means "the customer places an order"
fgraph add term pay-order --means "the customer pays the order"
fgraph add term ship-order --means "the warehouse ships the order"
fgraph add term customer --means "the one who buys"
fgraph add term warehouse --means "the one who ships"
fgraph add term followed-by --means "the activity done next"
fgraph add term done-by --means "who does the activity"
fgraph amend order-to-cash --category workflow
fgraph amend place-order --category activity
fgraph amend pay-order --category activity
fgraph amend ship-order --category activity
fgraph amend customer --category actor
fgraph amend warehouse --category actor
fgraph amend followed-by --category relation
fgraph amend done-by --category relation
fgraph relate place-order part-of order-to-cash
fgraph relate pay-order part-of order-to-cash
fgraph relate ship-order part-of order-to-cash
fgraph relate place-order followed-by pay-order
fgraph relate pay-order followed-by ship-order
fgraph relate place-order done-by customer
fgraph relate pay-order done-by customer
fgraph relate ship-order done-by warehouse
fgraph about order-to-cash
# order-to-cash
#   means  the steps from an order to its shipping
#   category  workflow
#   parts  pay-order, place-order, ship-order
#   added  2026-12-17 UTC
#   activities (3)
#     1  place-order  by customer  then pay-order
#     2  pay-order  by customer  then ship-order
#     3  ship-order  by warehouse
```

`fgraph about` of a term of the category workflow lists its activities under `activities (N)`,
after the day added, each on a line of its own: its place, its name, `by` and who does it, then
`then` and the activities it leads to that are listed after it, then `back to` and those it leads
to that are listed before it or itself. An activity belongs to a workflow by part-of: its
activities are the terms of the category activity that are part of it, so an activity part of two
workflows is listed in each, and a term part of it that is no activity, a workflow in it included,
is not listed. Two names are read, as written: their order is that of the declared relation
`followed-by` between two of them, and who does one is each term it is `done-by`, several in the
order they were related. A relation of any other name, as `cancels` or `approved-by`, is neither a
step nor an actor; one of another name meant as either is renamed to be read, as `fgraph amend next
--name followed-by`, which carries every relation by it.

Each activity comes after every activity that leads to it. Where that leaves a choice, between
several starts, between two that follow one, or where a loop leaves none whose leaders are all
listed, the activity whose term was added first goes first, then by name; where a loop leaves none
free, the next is taken from the activities on a loop that a listed one leads to, else from those
on a loop. So a workflow whose pay-order leads back to place-order is listed from place-order,
added first, as `2  pay-order  by customer  then ship-order  back to place-order`, and an activity
renamed keeps its place, since a rename keeps the time its term was added. Each activity is listed
once: one followed by itself goes `back to` itself. An activity with no actor reads `by no actor`,
and one joined to no other by `followed-by` comes last, in the same order; a step to a term of no
activity of the workflow is left out. A workflow with no activity prints no such line, and a term of
any other category or none prints as before.

The JSON of `fgraph about` of a workflow holds the key activities, a list in that order of
`{"name": "place-order", "actors": ["customer"], "then": ["pay-order"], "back_to": []}`, `[]` for
a workflow with none; a term of no workflow has no such key. The tool about of `fgraph mcp` answers
that JSON, with no argument of its own.

## Vocabulary and business model

### fgraph terms

`fgraph terms` lists the terms of the vocabulary with their meanings. A term is a node of the record with no flow, kept by its name:

```sh
fgraph add term gate --means "a check every deliverable passes before it lands"
fgraph terms                # for a record holding gate and one term of the project, lane:
                            # project (1)
                            #   lane  one work item in its own worktree
                            # process (1)
                            #   gate  a check every deliverable passes before it lands
fgraph show gate            # the term with its meaning and the day it was added
fgraph show S-0001#1        # the knowledge line of that ref, whole, with what supersedes it
```

`fgraph terms --format json` prints the same terms as one JSON list ordered by name, each with
name, means, is_a, part_of and side. is_a and part_of hold the terms it is a kind of and part of,
[] for none. side is "project" or "process": "process" for the 22 names the process of fgraph
holds and for a term put there with `fgraph amend TERM --side process`, "project" for every other
term. A record with no term prints [].
A term that has a category has one more key, category, "workflow", "activity", "actor" or
"relation"; a term with none has no such key. A term a declared relation starts from has one more
key, relations, a list of `{"from": "order", "relation": "paid-by", "to": "customer"}` in the order
of its file; a term that starts none has no such key, the term it ends on included.

`fgraph terms --format mermaid` draws the same terms as a Mermaid flowchart. For the three terms
invoice, credit-note (a kind of invoice) and invoice-line (part of invoice) it prints:

```mermaid
flowchart TD
  t_credit_note["credit-note"]
  t_invoice["invoice"]
  t_invoice_line["invoice-line"]
  t_credit_note -->|is-a| t_invoice
  t_invoice_line -->|part-of| t_invoice
```

Each term is one node, its id the prefix `t_` and its name with each `-` written `_`, its label the
name in quotes. Each relation is one edge labelled `is-a` or `part-of`. The node lines come by name;
the edge lines by source, then kind (`is-a` before `part-of`), then target. The names given narrow
the diagram as they narrow the list, a workflow named alone excepted: it is drawn with its
activities and each term they are done-by, as `fgraph about` lists them (S-0346), while its text and
JSON stay narrowed to it. An edge to a term not drawn is left out. A record with no
term prints `flowchart TD` alone. The output is checked by its lines; no Mermaid renderer is run.
The node of a term that has a category ends in `:::` and the category, as `t_customer["customer"]:::actor`;
no style is declared for the class. A declared relation is one edge labelled by its name, as
`t_order -->|paid-by| t_customer`, after the edges of is-a and part-of, by source, name and target;
none is drawn to a term not drawn.

A term that has a category prints it in brackets after its meaning, `  customer  the one who buys  (actor)`
in the text, and a term with none prints as before. `fgraph terms --category actor` lists the terms of
that category alone, in the same groups, order and formats, beside the names given too, and prints
`no terms of the category actor in the record` when none has it (`[]` in JSON, `flowchart TD` alone in
Mermaid), exit 0; a word that is none of `workflow`, `activity`, `actor` and `relation` is refused by
argparse, exit 2, naming them. `fgraph show` and `fgraph about` of a term print the category on a line
of its own after the meaning, and the JSON of `fgraph show` and that of `fgraph about` hold the key
category, each only where the term has one.

`fgraph terms NAME...` lists only the terms named, in the same groups, order and JSON shape as the
whole list; a name given twice is listed once, and a name that is no term is refused as `fgraph
show` refuses it, with nothing on stdout.

A term is of the process of fgraph when its name is one of the 22 fgraph holds
(backlog, blocked, bucket, bug, completed, criterion, delivery, development,
feature, gate, in-progress, knowledge-line, landing, planned, record, removed,
spike, story, task, term, upkeep, work-item), of the project otherwise; nothing
in its file says which.

The diagram of a workflow is `fgraph terms order-to-cash --format mermaid`, the workflow named
alone, which draws it with its activities and the terms each is done-by, each relation between two
of them an edge, a step back included:

```mermaid
flowchart TD
  t_customer["customer"]:::actor
  t_order_to_cash["order-to-cash"]:::workflow
  t_pay_order["pay-order"]:::activity
  t_place_order["place-order"]:::activity
  t_ship_order["ship-order"]:::activity
  t_warehouse["warehouse"]:::actor
  t_pay_order -->|part-of| t_order_to_cash
  t_place_order -->|part-of| t_order_to_cash
  t_ship_order -->|part-of| t_order_to_cash
  t_pay_order -->|done-by| t_customer
  t_pay_order -->|followed-by| t_ship_order
  t_place_order -->|done-by| t_customer
  t_place_order -->|followed-by| t_pay_order
  t_ship_order -->|done-by| t_warehouse
```

Any other term named alone, several names and a name given with `--category` narrow the diagram
as before; `--category` keeps of a workflow drawn its terms of that category alone.

### fgraph relate

`fgraph relate` relates two terms as `is-a`, `part-of` or a term of the category relation, and takes a relation back with `--remove`. Two terms are related by one of the two kinds fgraph keeps, `is-a` or `part-of`, with `fgraph
relate`; each side shows the relation:

```sh
fgraph add term lane --means "one work item in its own worktree"
fgraph relate gate part-of lane
fgraph show gate            # gate, with the line: part of  lane
fgraph show lane            # lane, with the line: parts  gate
```

`fgraph relate gate is-a check` shows `is a  check` under `gate` and `kinds  gate`
under `check`. Like `fgraph add term`, it is written on `main` alone.

A relation is taken back with `fgraph relate gate is-a check --remove`: it prints `unrelated gate
is-a check`, `show` lists it no more and both terms stand. It is refused, exit 2 and nothing
written, when `gate` holds no such relation (`gate is not is-a check`), and on a `wi/` branch.

A developer declares a relation of their own as a term of the category relation, with its meaning,
then relates two terms by it with the same command (S-0345):

```sh
fgraph add term paid-by --means "the one who pays for it"
fgraph amend paid-by --category relation
fgraph relate order paid-by customer      # related order paid-by customer
fgraph about order                        # order, with the line: relation  order paid-by customer
fgraph about customer                     # customer, with the same line
fgraph terms                              # under order:     order paid-by customer
```

The relation is kept in the file of `order` alone, under a table `[relations]` as `paid-by =
["customer"]`; a term with none has no such table, so its file is as it was. The commit of the
relate is `fgraph: relate order in the record` and that of a `--remove` `fgraph: unrelate order in
the record`, each changing that one file. `fgraph about` and `fgraph show` of each of the three
terms, `order`, `customer` and `paid-by`, print it on a line of its own, `relation  order paid-by
customer`, after the parts and before the day added, those it starts first; their JSON holds the key
relations, a list of `{"from": "order", "relation": "paid-by", "to": "customer"}`, only where the
term has one. A relation of a term to itself is printed once. `fgraph terms` prints it under the
term it starts from, `    order paid-by customer`, its JSON holds the key relations on that term
alone, and its Mermaid form draws it as `t_order -->|paid-by| t_customer`. `fgraph graph` holds it
as an edge of the kind `relation` with one more key, `relation`, its name: `{"kind": "relation",
"from": "order", "to": "customer", "relation": "paid-by"}`, so a relation named as a kind of edge,
`about` or `under`, is never read as that kind; `--side` keeps it as any edge with one end on the
side.

Either term may be of the project or of the process, with a category or none. Unlike is-a and
part-of, a declared relation may close a cycle and may relate a term to itself, as an activity
tried again follows itself, and `fgraph about TERM --through` never walks it: the lines about
`customer` are not reached from `order`. It is taken back with `--remove`, which prints `unrelated
order paid-by customer`, leaves the file of `order` as it was before the relate and leaves the
three terms. It is refused, exit 2 and nothing written: `'owns' is no kind of relation: is-a,
part-of or a term of the category relation, declared with fgraph add term owns --means TEXT, then
fgraph amend owns --category relation` for a word that is no term; `'paid' is no term of the
category relation: declare it with fgraph amend paid --category relation` for a term of another
category or none; `order paid-by customer is held already`; `order is not paid-by customer` for a
`--remove` of one not held; and on a `wi/` branch, `order is not related here: the branch
wi/S-0001-the-title writes S-0001 alone`. A rename of any of the three terms carries it; the removal
of any of them, and `--category` taking the category relation from `paid-by` (none or another
word), is refused while it stands, naming it: `customer cannot be removed: order paid-by customer
stands, taken back with fgraph relate order paid-by customer --remove` and `paid-by keeps the
category relation: order paid-by customer stands, ...`. `is-a` and `part-of` cannot take the
category relation: `is-a cannot take the category relation: fgraph keeps is-a itself`, and a term
of the category relation is refused the name `is-a` or `part-of` by `fgraph amend paid-by --name
is-a` with the same words, whether a relation by it stands or none, nothing written. A file
edited by hand that relates a term to no term, or by a word that is no term, is refused at every
read, as `PATH: relation names nobody, which is not in the record`; a loop is read. A record read
by an fgraph older than this one is refused whole, as `PATH holds no term:
relations is no key of the file`, once a term of it holds a declared relation: restart each
`fgraph mcp` and `fgraph watch` of that repository on the new version before the first relation is
written.

### fgraph graph

`fgraph graph` exports the whole record as one JSON document another tool reads:
every node with its kind -- feature, criterion, story, upkeep, bug, spike, risk, task, term, line or file --
its title, which for a term is its meaning, and its bucket where it has one, a
task also its `state` (backlog, started, blocked or completed); every edge with its kind and its two ends, `from` and `to`; and the knowledge
lines as a list of their own; a term node and a line node hold a side, project or process,
null for a line placed on no side, and each line of the list holds it too; a term node that has
a category holds it as the key `category`, and no other node holds that key; an edge whose two
ends differ in side crosses from one side to the other. It reads the record and writes nothing;
`json` is
its one format and its default, and another word is refused naming it. The order
is fixed, by id, so two runs on one record print the same bytes:

```sh
fgraph graph --format json
# {
#   "nodes": [
#     {
#       "id": "F-0001",
#       "kind": "feature",
#       "title": "Land work safely",
#       "bucket": "backlog"
#     },
#     {
#       "id": "S-0001",
#       "kind": "story",
#       "title": "Run the gate",
#       "bucket": "backlog"
#     },
#     {
#       "id": "T-0001",
#       "kind": "task",
#       "title": "Write the gate",
#       "bucket": "in-progress",
#       "state": "blocked"
#     },
#     {
#       "id": "gate",
#       "kind": "term",
#       "title": "a check every deliverable passes before it lands",
#       "bucket": null
#     }
#   ],
#   "edges": [
#     {
#       "kind": "under",
#       "from": "S-0001",
#       "to": "F-0001"
#     },
#     {
#       "kind": "about",
#       "from": "S-0001",
#       "to": "gate"
#     }
#   ],
#   "knowledge": [
#     {
#       "item": "S-0001",
#       "kind": "decision",
#       "noted": "2026-11-22T09:30:00+00:00",
#       "text": "a gate runs on main",
#       "about": [
#         "gate"
#       ],
#       "governs": [],
#       "ref": "S-0001#1"
#     }
#   ]
# }
```

The kinds of edge, in the order the document lists them, are `under`, `realizes`,
`task of`, `depends on`, `filed during`, `superseded by`, `supersedes`, `amends`, `is a`,
`part of`, `relation`, `about`, `noted on`, `governs` and `names`. An edge of the kind `relation`
is a relation a developer declared between two terms, and holds one more key, `relation`, its name;
two of one pair of terms come in the order of their names.

A Risk is a node of kind `risk` with its bucket, and its edges are those of a work item: `under` its Feature,
`depends on`, `filed during`, `about` and `task of`, an item filed during it and a line noted on it
(S-0325). The graph has one format, `json`, and no colour or shape of a node.

Every knowledge line with a ref is a node of kind `line` under its ref, its bucket `null`
when it is live and `superseded` when a later line supersedes it. A line is `noted on` its
work item or Feature, `about` each term it names, and `supersedes` each line it names.
A live line also `governs` each file it names, a node of kind `file`; `names` joins a Task
to a file it names, read as `fgraph brief` reads it; a superseded line governs none. The
decision of a Spike completed with this is a line of its own and a node; one completed before has no ref and is no node. The criterion a work item realizes is a node
of kind `criterion` under the id `F-0001:1` (the Feature, a colon, its place), titled with
its text and with no bucket, only where a work item realizes it; the work item `realizes`
it by an edge to it. The terms the rules of a file reach are read with
`fgraph about FILE --through` (S-0214, S-0265).

`fgraph graph --side project` prints the graph of one side alone, and `--side process` that of
the other (S-0343). A term and a knowledge line are of the side they hold, a line with none of
the process; every other node, a file too, is of the process. It keeps the nodes of the side,
each edge that touches one of them and the far end of that edge: a node outside the side holds
`outside` true, a node of the side holds no such key. An edge with both ends outside the side
is dropped, and a node reached only through an outside node with it. The `knowledge` list holds
the lines of the side, and the document names its side last, under `side`. With no `--side` the
output is what it was. Any other word is refused with exit 2, the line naming the two. The
work that touches the terms of the project, read with `jq`:

```sh
fgraph graph --side project | jq -r '.nodes[] | select(.outside) | .id'
# S-0001
fgraph graph --side code
# fgraph graph: error: argument --side: invalid choice: 'code' (choose from 'project', 'process')
```

Another tool asks the document what the record does not list in one view. With
`jq`, the work items about the term `gate`:

```sh
fgraph graph | jq -r '.edges[] | select(.kind == "about" and .to == "gate") | .from'
# S-0001
```

From a rule to the work items whose Tasks name the files it governs:

```sh
fgraph graph | jq -r '. as $g | $g.edges[] | select(.kind == "governs") | .to as $file
  | $g.edges[] | select(.kind == "names" and .to == $file) | .from as $task
  | $g.edges[] | select(.kind == "task of" and .from == $task) | .to'
# S-0001
```

## In sync with the code

### fgraph shortfall

`fgraph shortfall` lists where the record falls short of its vocabulary, one heading a kind, as
`item-about-no-term (2)`; the first kind lists the Features, the work items and the Risks about no term, never a
Task, under their bucket (`backlog`, `in-progress`, `completed`; a removed item is left out), each
as its id and its title. The second kind, `term-nothing-is-about`, lists each project term that no
Feature, work item or Risk (a removed one included) and no knowledge line is about, by name, with its
meaning and no bucket; a term of the process is left out. A kind that found nothing prints its
heading with the count 0. The third kind, `standing-line-no-file-no-term`, lists each live
standing line that governs no file and is about no term, whatever the bucket of its item, by its
ref (`S-0001#2`) and its text, with no bucket (S-0245). The fourth kind,
`standing-line-path-gone`, lists each live standing line, whatever the bucket of its item, whose governed path is gone, and beside a path git moved, read from the history, prints `moved to` and the new path;
a path is gone when no file or folder of that name is there, a trailing `/` ignored, from the top of the git work tree of the record; one finding per path, by its ref and the path, with no bucket (S-0246). The fifth kind, `doc-no-standing-line`, lists each doc that no live standing line
governs, the docs being `README.md` and every `docs/**/*.md`, by its path and its first heading,
with no bucket (S-0267). The sixth kind, `term-no-module`, lists each project term with no category that no module
is named after, by name with its meaning and no bucket, and the seventh, `package-no-term`, each
package named after no term of the project or of the process, by name; the modules are read from the disk under `src/`
(each folder directly under a folder of `src/` is a package; every file stem and folder name at
any depth, but those starting with `_` or `.`, is a name), and a term and a name match when they
are equal after lowercase, a hyphen read as an underscore and one trailing `s` dropped; a record
with no `src/` lists nothing under the two kinds (S-0271). A file or a folder that the key
`about.exclude` lists is not read by either kind (S-0402): a package under an excluded path is not
listed under `package-no-term`, and a term whose only module lies under one is listed under
`term-no-module`. When no name was read there (no `src/`,
an empty one, one that is a file, or one holding only names that start with `_` or `.`), the text
ends with the line `nothing was read under src/: term-no-module and package-no-term list nothing`
and the exit status is as before (B-0216). A part-of term is not listed under
`term-no-module` when a module named after one of its part-of ancestors, nearest first to any
depth, defines a type named after it (S-0304): a type and a term match when they are equal after
lowercase, `-` and `_` removed and one trailing `s` dropped, so `OrderLine`, `order-line` and
`order_lines` agree. A folder is read whole, every file below it counting, and a module that is not
valid Python is skipped; the line of a part still listed is unchanged and does not say where it
looked. It writes nothing and takes no lock (S-0230, S-0244). `--format json`
prints the same findings as one JSON document, `{"kinds": [{"kind": "item-about-no-term",
"found": [{"bucket": ..., "subject": ID, "title": ...}]}, {"kind": "term-nothing-is-about",
"found": [{"bucket": null, "subject": NAME, "title": MEANING}]}]}`, keys sorted, every kind present
even with `found` empty, and a key `src_read` that is `false` when no name was read under `src/`,
`true` else; another format is refused, exit 2, naming the word and the formats `text`
and `json`.

```sh
fgraph shortfall            # item-about-no-term (1)
                            #   backlog (1)
                            #     S-0003  the title of an item about no term
                            # term-nothing-is-about (1)
                            #   widget  a part that holds
```

`fgraph shortfall --since REF` lists the gaps of the two kinds `term-no-module` and
`package-no-term` alone that the state now has and REF has not (S-0331), so a team puts it in the
gate of its repository and a gap already there stops nothing. The two states are read by one rule
(S-0331#3): every file under `src/` that git does not ignore names its stem and its folders,
whatever its language, and only a Python file is read for its types. Now is the record as `fgraph
shortfall` reads it and the files under `src/` git tracks or could add, read from the disk,
uncommitted work included, in one git command; REF is its files under `src/` and its terms, read
from git in three git commands however many the files, and nothing is stored. An empty folder or
one git ignores, as a folder left with a bytecode cache alone, names nothing on either side; a link
or a submodule is a name alone; a file a sparse checkout leaves off the disk is still a file now.
The paths of `about.exclude` are left out of both states, so a package added under one is no new
gap. So a run on REF with nothing changed finds no new gap. `fgraph shortfall` with no `--since` reads
every path under `src/` on the disk as before. A gap is new when its subject is listed now and was not at REF: a package added,
a term added with no module, a term whose module the work removed; a part-of term covered at REF
by a type in the module of its whole is no gap (S-0304). A REF with no name under `src/` holds
each of its project terms as a gap already (S-0340): the first package a branch adds names only
itself, and a term the branch adds with no module is the new gap. The plain `fgraph shortfall`
still names each such term, as the gap it is until a module is named after it. It prints the two
kinds as `fgraph shortfall` does, each with its new gaps, or `no new gap since REF` when there is none, and ends
with exit 1 for a new gap, as `fgraph scope` ends, 0 with none, and 2 for a refusal: a ref git does
not know is named as one, and a record in no git work tree is refused. A run on REF itself prints
`no new gap since REF`. `--format json` prints the two kinds, each with `found` empty or not, and
the same exit status. It writes nothing and takes no lock. The tool shortfall of `fgraph mcp`
takes no `since`.

```sh
fgraph shortfall --since main   # package-no-term (1)
                                #   other
                                # exit status 1
```

A new gap is closed by naming it: a term is added on main and taken with `fgraph sync`, or the
package takes the name of a term. `make check` runs the command last, as the target `gaps`.

## Working with AI agents

### fgraph brief

`fgraph brief` prints the whole brief of a work item, a Risk too (S-0325), in any state, the input a
coordinator hands an agent: the text of `fgraph show`, then the branch and the
worktree git holds for it under `Worktree`, its Feature with its knowledge, the
lines of the record that govern a path one of its Tasks names under `Governed by`,
and the terms it, its Feature or a line under `Governed by` is about under
`Terms`. A section with nothing in it is left out. A Task names a path in its
title, its output or its description by the rule the complete of a Task reads, under fgraph complete.
Under `Governed by` a line a later line supersedes is left out, as `fgraph about` of a file
leaves it out; `fgraph knowledge` lists every one. A line of the Feature or of the work item that a
later line supersedes is listed, ending with `(superseded by REF)` as `fgraph show` lists it,
and holds `superseded_by`, a list of refs, in the JSON. A started work item is told under
`Superseded since its start` each such line superseded since it started, with the refs of both. `--format json` prints the same as one
JSON document, keys sorted and `null` for nothing, the same bytes on two runs. A
Feature id, a Task id and an id the record does not hold are refused, exit 2:

```sh
fgraph brief S-0002
# S-0002  Hold the landing
#   ...
# Worktree
#   branch       wi/S-0002-hold-the-landing
#   path         /work/project.worktrees/S-0002-hold-the-landing
# Feature
#   F-0001  in-progress  Land work safely
# Governed by
#   decision  2026-11-22 UTC  S-0001#1  the gate holds no state
# Superseded since its start
#   S-0001#1 superseded by S-0003#1 on 2026-11-23 UTC
# Terms (1)
#   gate  a check every deliverable passes before it lands
fgraph brief S-0002 --format json
```

Before it commits the work of a Task, an agent asks which files it changed that the brief
of the started Task does not name: `fgraph brief S-0002 --not-named` prints, in place of
the brief, each file changed and not committed in the worktree of the work item -- a tracked
file changed, staged or not, and a new file git does not ignore -- that the title, the
expected output and the description of its started Task do not name, by the rule `fgraph
complete` holds the commit of the Task to; nothing when every file is named. The files of
the record are never listed. `--format json` prints them as a JSON list. Run on main or in
the worktree it reads the worktree. Its error output says each file changed and not committed in
the checkout of main, on its line as `checkout of main: <path>`, whether the brief names it or
not, never a path git ignores nor a file of the record, under `--format json` too (B-0051); an
empty output still says every file of the worktree is named. It writes nothing. With no Task
started, between two Tasks
or once all are completed, it lists instead the files changed on the branch since it left main,
committed or not, that no Task of the work item names. A work item with no worktree and no
started Task, and a record outside a git work tree, are refused, exit 2:

```sh
fgraph brief S-0002 --not-named
# docs/notes.md
# (error output) checkout of main: other.txt
```

### fgraph hand

`fgraph hand` hands a started work item over to another agent, by name. A started work item is handed to another agent, or to one when it holds none,
with `fgraph hand ID --agent NAME`, the name required. It says `handed S-0001
to opus-b2` and commits `fgraph: hand S-0001 to opus-b2 in the record`; the agent
is replaced and the file keeps no history of the ones before it. With the
development on it is written where the Tasks of the work item are: in its
worktree, or from main with `--dir` on the `.fgraph` of that worktree. On main
without it, the refusal of main names the worktree. It exits 2 and writes
nothing for a work item in Backlog, completed or removed, for a Task or a
Feature, for a name that is no agent and with the development off:

```sh
fgraph hand S-0001 --agent opus-b2    # in the worktree of S-0001
# handed S-0001 to opus-b2
fgraph --dir /src/project.worktrees/S-0001-raise-the-stories-fgraph/.fgraph hand S-0001 --agent opus-b2
# handed S-0001 to opus-b2
fgraph hand S-0001 --agent opus-b2    # on main
# fgraph: error: S-0001 is started: its Tasks are written in its worktree, /src/project.worktrees/S-0001-raise-the-stories-fgraph
```

### fgraph scope

`fgraph scope` tells whether the brief of the started Task allows a write to a path. A PreToolUse hook asks before a write whether the brief allows it: `fgraph scope PATH` exits 0
when the brief of the started Task names the path or git ignores it, 1 with one line on the error
output when it does not, and 2 on a refusal. The tree of the path decides the work item, wherever
fgraph runs; under the trunk the checkout is answered by the started Task. It writes nothing.

```sh
fgraph scope src/named.py
# exit 0, nothing said
fgraph scope other.txt
# fgraph: other.txt is out of the brief: T-0001 of S-0001 does not name it
# exit 1
```

### fgraph goal

`fgraph goal` prints the `/goal` line that starts the work items of a Feature. `fgraph goal F-0001` prints one `/goal` line for a developer to paste into Claude
Code, naming the work items of the Feature in Backlog in the order they start. It
reads the record and writes nothing, and fgraph never sets the goal itself. The ids,
`development.parallel`, `limits.started` and the hours come from the record and the option; the rest
is fixed text. `--hours N` bounds the goal, 8 by default. It is refused, exit 2, for
a record whose `development.enabled` is off or whose `development.driver` is not
`agent`, for a Feature with no work item in Backlog, for a Feature whose first work item in
Backlog has no Task or whose work item in Backlog has no complexity (a Feature needs Tasks on its
first work item alone, and complexity on every one), refused in the words of the start of the
Feature (the Task line is `F-0001 cannot start: S-0001 has no Task to start with`), and for hours that are
not a whole number of 1 or more:

```sh
fgraph goal F-0001 --hours 4
# /goal Develop F-0001 until fgraph show F-0001 lists S-0001, S-0002 and S-0003 completed, or stop after 4 hours. This session is the coordinator: it hands each whole work item to one subagent, at most 3 at once as development.parallel says. The goal is met as well when this session prints [HALT] <id>: <the decision needed> on a change to a criterion, a Task or the scope of a work item, or a removal, that the developer has not agreed.
```

### fgraph context

`fgraph context` is the one command a SessionStart hook runs, and the tool context of fgraph mcp
gives the same text, taking directory alone, to a session that runs no such hook (S-0239). It prints what `fgraph
status` prints, the notes of local/inbox above the Backlog among them (S-0204; in a worktree of a work item, those of the checkout of main, as status lists them), then the
term names of the record: `project:` names the terms of the project and `process:` those
of the process, each name sorted, with no meaning (`fgraph about TERM` reads it). Then the
live standing lines, newest first, each on its line as its ref, the files it governs or
`no file`, the terms it is about or `no term`, and the first sentence of its text on
one line (S-0261): it ends at a full stop followed by whitespace and a capital letter, or
at the end of the text, and is cut to 200 characters, its three dots included; no
summary is stored beside a line. At most half of what the budget has left. Then the
open questions of the record, the live lines marked open, newest first, each on its line
and cut to 150 characters, as many as fit. The open questions take all that is left. A
section that leaves lines out ends in its own closing line: `... N more terms: fgraph
terms` for names, `... N more standing lines: fgraph knowledge --live --mark standing`
for standing lines, and `... N more: fgraph knowledge --live` for the live lines it did
not print, the open questions left out and the live lines neither open nor standing. A
status longer than the budget keeps every bucket header and the item lines that fit, whole and
in order, and ends in `... N more status lines: fgraph status`. The
whole is at most `--budget` characters, 10000 where none is given. A budget that is no
whole number of 1 or more, or under the headers of the status and the closing lines, is
refused in one line and exits 2. It writes nothing and takes no lock.

```sh
fgraph context
# Backlog (1)
#   S-0001  []  a title
# In Progress (0)
# Completed (0)
# project: agent
# process: backlog
# S-0001#1  src/a.py  agent  keep one file per item
# 2026-11-30 UTC  finding  S-0001#2  is the queue one file too  (open)

fgraph context --budget 0
# fgraph: error: the budget is '0': give a whole number of 1 or more

fgraph context --budget 10
# fgraph: error: the budget of 10 characters is under the 198 the status and its closing line take: give --budget 198 or more
```

### fgraph mcp

`fgraph mcp` serves the record to an agent session as tools, over stdio. Every tool refuses, as an
error of the tool and before the command runs, a value that begins with a dash in an argument the
command reads as a positional word, X being the value as sent:

- refused: X is no id of an item: an id does not begin with a dash
- refused: X is no name of a term: a name does not begin with a dash
- refused: X is no key of the configuration: a key does not begin with a dash
- refused: X is no value of a key: a value does not begin with a dash
- refused: X is no title of an item: a title does not begin with a dash
- refused: X is no kind of a relation: a kind does not begin with a dash
- refused: X is no ref of a line: a ref does not begin with a dash

A text after a flag of the command (a note, a reason, a message, a description) stays text
(B-0250). An agent session reads the record with no shell through `fgraph mcp`, a stdio
server of the Model Context Protocol: the session starts it, lists its tools
and calls them; each call is a run of fgraph in the directory it names,
the checkout of main or the worktree of a work item, and is given what the command
prints; a refusal comes back as its one line. The calls of the tools that write
run on a thread for each directory they name, by its real path: the calls of one directory run one
after the other, in the order read, and those of two directories side by side, so a write on main is
not held by the gate of a commit in a worktree. A read is answered while a write runs once that write is 2 seconds old, before the
reply of the write; a read sent behind a quicker write waits for it, so a move and the read sent with
it stay in order (B-0224). The server writes nothing itself
its reply to initialize gives one sentence of instructions that names the tool context, the
read a session calls first, and says an id is as S-0001, T-0001 or R-0001, which no tool of the moves
lists in its arguments. The server writes nothing itself
and ends when the session closes its input, or once the reader of its output has closed: the first
reply that is refused shows it, the calls it has read by then still run, each change whole in the
record, and the status is 0 at the next line it reads or at the end of its input; the nine reads
of fgraph mcp are
status, brief, show, knowledge, about, context, shortfall, tracker_plan and tracker_drift, the six
of the record but context given the JSON its command prints
with `--format json`; the tools tracker_plan and tracker_drift take only the directory and answer what `fgraph tracker plan` and `fgraph tracker drift` print, a refusal of the command as an error of the tool; the commands no tool serves are listed with the reason of each in the section Commands no tool serves of [docs/agents.md](agents.md#commands-no-tool-serves), the tool tracker_push, a write and no read, answers `fgraph tracker push` under `tracker.approver = agent` and refuses under `developer`, and the tool tracker_pull, a write and no read, answers `fgraph tracker pull`; the tool shortfall takes only the directory and answers what `fgraph shortfall --format json` prints; the tool show takes the ref of a knowledge line too, as `S-0001#2`; the tool knowledge takes, each as the option of the command,
kind, about, search, live,
unreached, mark (standing or open), side (project or process) and unplaced, a boolean false by default that lists the lines placed on no side alone, so a session reads the live
standing lines alone with live and mark; the tool status gives the short document of
`fgraph status --format json --short`, so a big record is answered in the result itself, with
backlog true the whole Backlog in its order (`fgraph status --backlog --format json --short`), and
a work item is read whole with the tool show; every knowledge line of the JSON of brief, show and about holds its ref, as S-0001#2, null where a line has none, its mark, null where it has none, and its side, project, process or null; the text of brief, show and about lists each line with its ref and, after its text, its mark and its side. Beside them, the moves of fgraph mcp
are start, hand, block, unblock, note, place (directory, ref, side), commit (directory, id, message) and complete, each called in
the directory its command is run in, main for the start of a work item, its worktree for its Tasks.
The tool place sets the side of a knowledge line: it runs `fgraph place --side SIDE REF` with the ref as S-0001#2 (a ref that begins with a dash is refused, as a positional word is) and the side project or process; a line that holds its side is refused as an error of the tool, and a side that is neither word is refused by the arguments, nothing written; it is a write served as one (S-0381).
The commit runs `fgraph commit` in the worktree the call names and answers with its line, which ends
with the sha the tool complete takes; the warning of a dirty checkout of main follows the line as a
second text. The tool sync, with directory alone, runs `fgraph sync` in the worktree the call names
and answers with its line: the merge of main into its branch, or the line that the branch holds
main already.
Also, the tool note takes the options of fgraph note: mark, standing or open, side, project or
process, and about, governs and supersedes, each a list (B-0048).
Also, the tool about takes through, a boolean false by default: true leaves out the touched_by of a file, so its answer holds the lines that govern it and the terms they reach, as `fgraph about ID --format json --through` prints them. Also, the tool brief takes not_named, a boolean false by default: true lists the files changed in the worktree that its started Task does not name, as `fgraph brief ID --format json --not-named` prints them.
The id of the tool start is optional:
with no id the tool start takes the first line of the Backlog that can start, as `fgraph start --agent NAME` does, and answers with the line that names it; the status tool holds `next_to_start`, the line it would take.
A coordinator lands a work item and answers its closing with the tools land and verify, run
on main, and no tool of fgraph mcp takes the approval of a landing.
A coordinator files a plan with no shell through the adds, one tool per kind -- add_feature,
add_story, add_upkeep, add_bug, add_spike, add_risk, add_task and add_term -- and through amend, remove
and reorder; each takes the options of its command as arguments, an option given several times as
a list, and is called in the directory fgraph writes that move in.
The tool amend takes option and measure, each a list, as fgraph amend does (S-0276): it states a Spike of yes or no in Backlog as options, or replaces those of one.
The tool add_spike takes option and measure, each a list, as fgraph add spike does (S-0276): its hypothesis or its options, with the measures they are compared on.
Also, the tool land takes about and governs, each a list, as fgraph land does: the terms and the files the decision of a Spike is kept about and governs.
The tool add_risk takes title, trigger and impact, which the command requires, and response, parent,
complexity, depends_on, filed_during, about and description, as `fgraph add risk` does (S-0323); it takes
no realizes, amends or external_name, as the command takes none, and refuses each as an argument not
known. It is called on main and answers what the command prints. The tools complete and land take a Risk as their commands do: complete of a Risk with
no Task, with its decision and its answer, and land of a Risk started, with the answer mitigated and
its decision; a call the command refuses is the tool error holding its line.
The tools brief, about, shortfall, knowledge and show answer a Risk as their commands do (S-0325).
The tool add_task takes guard, true for a Task whose check is meant to pass on its first run, as fgraph add task --guard does (S-0206).
The tool add_task follows the add of a Task as it is: its check is left out for a Spike, whose one Task
fgraph makes a guard with its built check, and a second Task of a Spike is refused (S-0311).
The tool add_task refuses a check given to the Task of a Spike as fgraph add task does: the same line, and no Task written.
The tool amend takes guard too, true to make the check of a Task in Backlog or started a guard, as fgraph amend --guard does (S-0288, B-0280).
The tool amend refuses a check given to the Task of a Spike as fgraph amend does: the same line, and nothing written.
The tool amend takes trigger, impact and response of a Risk as fgraph amend does (B-0204): a blank response clears it, and a Story refuses each with the text of the command.
The tool amend takes external_name too, AB#123 or none, as fgraph amend --external-name does (S-0409): in every state, of a work item or a Feature, with the same refusals and nothing written.
A session closes and configures a record with no shell: release tags the head of main with its next
version, or the one it is given, goal prints the /goal line of a Feature, config_show lists the
configuration, config_set sets one key and config_unset clears one key to its default, each called on main.
config_unset refuses the keys config_set refuses, and answers ``refused: KEY is the developer's to clear; run `fgraph config unset KEY` yourself``; the developer clears them with fgraph config unset (S-0380).
config_set refuses development.approver, development.gate, delivery.push, delivery.bump, delivery.install, development.lint, tracker.token-file, tracker.resolution-text, delivery.main and delivery.approver, tracker.name, tracker.organization, tracker.project, tracker.area, tracker.team and tracker.iteration, development.enabled, development.merge, delivery.tag, delivery.install_at, development.mode, git.commit, about.exclude and tracker.approver, the keys that hold a word of the developer, and answers ``refused: KEY is the developer's to set; run `fgraph config set KEY VALUE` yourself``; the developer sets them with fgraph config set. The six tracker keys are held so that no session aims a read of the tracker, or an answer of a drift, at another organization or project the token reaches. Known limit: the refusal binds a session that holds the tools alone, and a session with a shell can still type fgraph config set.
The tool complete refuses the answer accepted of a Risk (S-0323), the one answer the developer alone gives: it runs nothing and answers the tool error ``refused: the answer accepted is the developer's to give; run `fgraph complete R-0001 --answer accepted --decision TEXT` yourself``, and the developer types that command. It reads the id of the call, so an item that is no Risk keeps the word, since an option of a Spike may be named so. The other answers of a Risk, resolved, mitigated and occurred, the tool gives to the command with the decision.
An agent reads and relates the terms of the record through the tools terms and relate: terms gives
the JSON list fgraph terms --format json prints, and relate writes that one term is-a or part-of another, or is related to it by a term of the category relation, or with remove takes that relation back, on main
alone; a term itself is added with the tool add_term, and its meaning is changed in place with the tool amend, which takes means on a term as fgraph amend TERM --means does. It takes name on a term as fgraph amend TERM --name does: the name of a term is changed, everything about it following. It takes side on a term, project or process, as fgraph amend TERM --side does. It takes category on a term, one of workflow, activity, actor and relation or none, as fgraph amend TERM --category does. The tool terms gives the key category of a term that has one, and the key relations of a term a declared relation starts from, and takes category, one of the four words, as fgraph terms --category does. The tool terms takes names, a list of text that is empty by default: with names it answers the JSON of only those terms, as fgraph terms --format json NAME... prints it, and a name that is no term is a tool error.

```sh
claude mcp add fgraph -- fgraph mcp
# the session lists the tools of fgraph, as mcp__fgraph__status and mcp__fgraph__brief
# a complete whose check fails is given back as a tool error:
# fgraph: error: T-0002 cannot complete: its check "exit 3" exited with status 3
```

## Teams and releases

### fgraph delivery

`fgraph delivery` prints what the commit of a last Task, a landing and a release each run,
and the command that sets a step that is off. It reads the configuration alone: it writes
nothing, takes no lock and exits 0. Each of the three is one line of its steps in the order
it names them: the commit holds the gate; the landing the gate, the merge, the push, the tag of
`delivery.tag` and the install, which under `delivery.install_at = release` ends with
`, when it tags` with a tag set and is no step with `delivery.tag = none`; the release the
bump, the tag it makes, the push and the install, and no gate. A step that is off reads
`off`, two dashes and the command that sets it:

```sh
fgraph delivery
# commit of a last Task: gate: off -- fgraph config set development.gate COMMAND
# landing: gate: off -- fgraph config set development.gate COMMAND; merge: merge-commit; push: off -- fgraph config set delivery.push true; tag: off -- fgraph config set delivery.tag close; install: off -- fgraph config set delivery.install COMMAND
# release: bump: off -- fgraph config set delivery.bump "COMMAND {version}"; tag: the next v*; push: off -- fgraph config set delivery.push true; install: off -- fgraph config set delivery.install COMMAND
```

A step set to a command reads that command, a push that is on reads `on`, and under
`delivery.main = "pull-request"` it reads `on, by a pull request`. With the development off
it says `no landing exists and no gate runs until development.enabled is true` and prints the
line of the release, which delivers with the development off. Under `development.mode = trunk`
it says `no landing exists under development.mode = trunk` and keeps the lines of the commit
and of the release.

### fgraph release

`fgraph release` tags the trunk: with `--yes`, `--patch`, `--minor` or
`--version` it makes an annotated `v*` tag on the head of `main`, in the
checkout of `main`, and prints it; with none of them it prints the plan and
tags nothing. The version is the next
minor when a Story or a Bug was completed since the last `v*` tag, else the
next patch, and `v0.1.0` when the repository holds no `v*` tag yet:

```sh
fgraph land S-0002 --message "feat: land the Stories listed under InProgress"
# landed S-0002 at 85c8d69
# run: a second Story is added -> fgraph status lists both under Backlog
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND

fgraph verify S-0002 --yes "make check: all checks passed"
# verified S-0002

fgraph release
# next v0.2.0 (minor: S-0002 is a Story); tag with --yes, --patch, --minor or --version

fgraph release --yes
# tagged v0.2.0 at 3becb1b
# fgraph: warning: nothing was installed: install: off -- fgraph config set delivery.install COMMAND
# fgraph: warning: main and the tag were not pushed: push: off -- fgraph config set delivery.push true

git tag -n1
# v0.1.0          release v0.1.0
# v0.2.0          release v0.2.0
```

A release that makes its tag says on the error output what it did not deliver,
with the development on or off: where `delivery.install` is not set,
`fgraph: warning: nothing was installed: install: off -- fgraph config set
delivery.install COMMAND`, and where `delivery.push` is false, `fgraph:
warning: main and the tag were not pushed: push: off -- fgraph config set
delivery.push true`, in that order and before any error line of the run. The
exit status, standard output and the tag are as with both set. The plan, a
refusal and a release left waiting for its record-pull-request say neither.

With two Stories completed since the last tag, the plan names both, in the plural of their kind:

```sh
fgraph release
# next v0.2.0 (minor: S-0001, S-0002 are Stories); tag with --yes, --patch, --minor or --version
```

An Upkeep or a Spike alone since the last tag tags the next patch, `v0.2.1`
after `v0.2.0`. A work item is completed since the last tag unless that tag
holds the commit it is completed at, so one landed just before the tag is
never counted again; one that names no commit, as one completed with the
development off, is taken by its completed time against the time of the tag.
The plan names the version, the bump and the items that raise it, and exits 0
with no tag, no `delivery.bump` run, no install and no push. `--yes` tags the
version it printed, `--patch` or `--minor` the next of that bump instead, and
`--version` names the version in place of the next one, as `--version v1.0.0`
for a major; the four exclude each other.

Where `delivery.approver = "developer"` (`agent` by default, and the key not
set is `agent`), a release that tags waits for the word of the developer:
`--yes`, `--patch`, `--minor` or `--version`, with no `--approved` on the
command line, exits 2 with one line that names the key and the flag, before
anything is made, changed, run or asked -- no tag, no commit, no push, no bump,
no install, no pull request -- whatever else the release would refuse. With
`--approved` it releases as above. The plain `fgraph release` is never held: its
plan prints, and names `--approved` with the flags that tag. The key is the
developer's to set, since no tool takes the flag, and a landing, its tag at the
close of a Feature and its install are those of `development.approver` and stay
as they are. An fgraph older than the key refuses the whole configuration that
holds it, so the key is set once every machine runs one that knows it:

```sh
fgraph config set delivery.approver developer
fgraph release
# next v0.2.0 (minor: S-0002 is a Story); tag with --yes, --patch, --minor or --version, each with --approved

fgraph release --yes
# fgraph: error: fgraph release cannot tag: delivery.approver = developer, a release waits for the developer -- the developer runs it again with --approved on the command line, which no tool takes

fgraph release --yes --approved
# tagged v0.2.0 at 3becb1b
# fgraph: warning: nothing was installed: install: off -- fgraph config set delivery.install COMMAND
# fgraph: warning: main and the tag were not pushed: push: off -- fgraph config set delivery.push true
```

A throwaway repository does not set the key, so a command written for it holds
no `--approved` and is refused in a checkout that sets it.

A tag is never moved or deleted: a version that is tagged already is refused.
A version below the last tag is refused, exit 2, naming the version and the last tag.
A release with nothing completed since the last tag is refused under the plain call,
`--yes` and `--minor`. `--patch` and `--version` tag it all the same on a commit on main since the tag.
With no such commit every flag is refused. One while a Story, a Bug or an Upkeep
completed since the last tag holds no answer of `fgraph verify`, yes or no, is refused
too, each one named, a Story whose criterion is the release aside (below). Each exits 2
and tags nothing, and so does a release run off the checkout of `main`, as a
start is. With the tag of the last release on the newest commit of main, the line names
the tag:

```sh
fgraph release --yes
# fgraph: error: main is already released as v0.2.1: nothing is completed since

fgraph release --yes
# with a commit on main since the tag
# fgraph: error: nothing is completed since v0.2.1: no release -- complete a work item first

fgraph release --version v0.2.1
# fgraph: error: v0.2.1 is tagged already: a tag is never moved or deleted -- name another with --version

fgraph release --version v0.1.5
# fgraph: error: v0.1.5 is below v0.2.1, the last tag -- name a version above it with --version

fgraph release --yes
# fgraph: error: S-0003 not verified since v0.2.1: no release -- run fgraph verify on each first
```

One Story is let through with no answer: a Story whose criterion is the release,
which a release cannot wait on. Its When opens with `fgraph release` alone, with
or without `runs`, or with `--yes`, `--patch`, `--minor` or `--version X`,
whatever words follow, as `fgraph release --version v0.1.0 runs on main`. A When
that opens otherwise, as `the developer runs fgraph release`, or holds another
flag, as `--help`, is asked as before, and so are a Bug and an Upkeep. The flag
and the version of the When are not compared with those of the release, and the
release writes no answer. After the tag is made, and not with the plan, it
prints for each such Story that it is verified on the run of the tag, and the
answer is still yours to keep with `fgraph verify`, yes or no:

```sh
fgraph release --version v0.1.0
# tagged v0.1.0 at ff6066e
# S-0001 is verified on the run of v0.1.0: keep the answer with fgraph verify S-0001 --yes TEXT or --no TEXT
# fgraph: warning: nothing was installed: install: off -- fgraph config set delivery.install COMMAND
# fgraph: warning: main and the tag were not pushed: push: off -- fgraph config set delivery.push true
```

A Story an earlier release let through that still holds no answer of
`fgraph verify` is named by the plan and by the run that tags, on a line of its
own, which holds no "is verified": it was let through by an earlier release.
The release is not held by it, a yes or a no kept with `fgraph verify` ends the
line, and a Bug, an Upkeep and a Story with another When are not named:

```sh
fgraph release
# next v0.2.0 (minor: S-0002 is a Story); tag with --yes, --patch, --minor or --version
# S-0001 Tag the release was let through by an earlier release with no answer: keep the answer with fgraph verify S-0001 --yes TEXT or --no TEXT
```

A Spike closes on its own answer and is not asked; a no is an answer, and the
Bug it files is its own work item. With no `v*` tag yet every completed Story,
Bug and Upkeep is asked. The tag a landing makes under `[delivery] tag` asks
for none.

With `[delivery] push = true` the tag is pushed to the remote `main` tracks,
once it is made, on a line of its own. A push git refuses leaves the tag as
it is, made and not pushed, and exits 2 ending with the command that pushes it:
`-- v0.2.2 is tagged at 94959ae, it is not pushed -- run git push origin
refs/tags/v0.2.2:refs/tags/v0.2.2`. `fgraph release` makes no second tag for the
same commit, so that command is left to you. The lines said before stay on the
output, and `[delivery] install`, when set, runs as after a push taken, so the
release is installed: the refusal is the last line of the error output, and the
note of the install is committed on main and not pushed, since a push of main
carries the tag along where git is set to. The output says it waits for the
push of the tag:

```sh
fgraph release --yes
# tagged v0.2.2 at 94959ae
# installed: make install passed
# the note of the install of v0.2.2 waits on main: push main once v0.2.2 is pushed
# fgraph: error: git push --quiet origin refs/tags/v0.2.2:refs/tags/v0.2.2 failed: ... -- v0.2.2 is tagged at 94959ae, it is not pushed -- run git push origin refs/tags/v0.2.2:refs/tags/v0.2.2
```

```sh
fgraph release
# tagged v0.2.2 at 94959ae
# pushed v0.2.2 to origin
# fgraph: warning: nothing was installed: install: off -- fgraph config set delivery.install COMMAND
```

A version the project keeps in a file of its own, as `pyproject.toml`, is not
bumped by `fgraph release` unless `[delivery] bump` is set (below). In the
checkout of flowgraph, `make dist` refuses a
version of `pyproject.toml` other than that of the last `v*` tag reachable from
HEAD, before it runs `make check`, so the wheel of a release carries the version
of its tag: bump the version in a commit, then let `fgraph release` tag it.

```sh
make dist
# make dist: refused -- pyproject.toml names 0.19.0, the last tag v0.20.0: bump the version of pyproject.toml to 0.20.0
```

`[delivery] bump` is one command line that holds `{version}`, with no default:
left out, `fgraph release` bumps nothing, as above. When it is set, the release
runs the command through the shell at the top of the work tree of `main` once
the version is computed and before the tag, `{version}` put in place as X.Y.Z,
without the `v`; commits what the command changed, alone, under the subject
`chore(release): bump the version to X.Y.Z`; and tags that commit, so the file
under the tag names the version. A release that sets it is refused, exit 2, with
no commit and no tag, while the tree holds an uncommitted change, and when the
command exits with another status than 0; the files a failed command changed
stay as they are, for the developer to take back, since fgraph reverts nothing.
A command that changes no file commits nothing and says so, and the tag is on
the head of `main`. Under `push = true` `main` is pushed before the tag when the
bump made a commit, or when, after a fetch, it holds commits the remote `main`
lacks, on a line of its own (nothing is said where the remote holds it); a push
git refuses makes no tag, exits 2 and ends on `main is not pushed, v0.2.0 is not
made -- run git push origin refs/heads/main:refs/heads/main, then run fgraph
release --version v0.2.0` (the line that names `delivery.main` for TF402455
instead, and `--approved` where the developer approves); a `main` that tracks no
remote is refused before the bump; under `delivery.main = "pull-request"`
the bump commit reaches the remote `main` by a record-pull-request in its place
(below). A key that holds a command is the
developer's to set: `config_set` of the tools refuses it as it refuses
`development.gate`.

```toml
[delivery]
bump = "printf '%s\\n' {version} > VERSION"
```

```sh
fgraph release --yes
# bumped to 0.2.0 at 3becb1b
# tagged v0.2.0 at 3becb1b
# fgraph: warning: nothing was installed: install: off -- fgraph config set delivery.install COMMAND
# fgraph: warning: main and the tag were not pushed: push: off -- fgraph config set delivery.push true
```

The tag a landing makes under `[delivery] tag` is not bumped: it bumps no
version in a file of the project, whatever `bump` holds.

`[delivery] install` is one command line, with no default: left out, a landing
and a release end as they did before the key. When it is set, each ends by
running the command through the shell at the top of the work tree of `main`,
last: a landing once its work item is completed and its worktree removed, a
release once its tag is made and, under `push = true`, pushed. On a pass the
output ends with `installed: COMMAND passed`. A command that exits with another
status than 0 is said loudly, on the error output, and undoes nothing: the
landing or the tag stands, the output keeps its lines, and the command exits 2.
Under the default `install_at`, a landing that passes keeps the line
`installed: COMMAND` as a progress line of
the landed work item, which `fgraph show` lists under Progress, and commits it
as `fgraph: note the install of S-0001` before the last push of `main`, so that
push carries it. A release that passes keeps the install once for its tag, in
`.fgraph/releases/TAG.toml` (`install = "COMMAND"`), commits it as `fgraph: note the
install of v0.2.0` and, under `push = true`, pushes `main`; under
`delivery.main = "pull-request"` it pushes nothing and ends with `the note of the
install of v0.2.0 waits on main for fgraph record push`, since carrying it would
cost a second record-pull-request for each release. It writes no line on
the work items it holds, and a failing or unset install writes nothing. A
landing through a pull request that only publishes its branch runs no install.
The key holds a command, so it is the developer's to set: `config_set` of the
tools refuses it, as it refuses `delivery.bump`.

`[delivery] install_at` says when the install runs: `landing-and-release`, the
default, as above, or `release`. Under `release` a landing that makes no tag
runs no install, prints no `installed:` line and keeps no progress line, and
`fgraph show` of its work item answers `installed no`, with no such line under
Progress, until a release that holds its commit has run the install, or a later
landing that tags: then it answers `installed yes`. A line noted at an earlier
landing is not read under `release`. Any other value is refused with exit 2,
naming the two. `config_set` of the tools refuses it as the developer's to set.

A landing that makes its tag under `release`, which `delivery.tag` asks of it,
runs the install itself once the tag is made, since no later release holds its
commit. It prints `installed: COMMAND passed` and keeps the install once for
that tag, as a release does, so `fgraph show` of every work item the tag holds
answers `installed yes`; no progress line is kept. The note is committed as
`fgraph: note the install of TAG` and the last push of `main` carries it. Under
`delivery.main = pull-request` with `delivery.push = true` the tag is made after
the carry, and the install after it: the note waits on `main` for `fgraph record
push`. A tag left unmade there installs nothing. A failing install exits 2 with
`fgraph: error: delivery.install = "COMMAND" exited with status N -- the landing
stands` and keeps nothing.

```toml
[delivery]
install = "make install"
```

```sh
fgraph land S-0001 --message "feat: land the Stories listed under Backlog"
# landed S-0001 at 3becb1b2c8e4d0a7f1d9a3b5c7e9f1a2b4c6d8e0
# installed: make install passed
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
```

```sh
fgraph release --yes
# tagged v0.2.0 at 3becb1b
# installed: make install passed
# fgraph: warning: main and the tag were not pushed: push: off -- fgraph config set delivery.push true
```

Under `pull-request` with `delivery.push = true`, a release that tags pushes
`main` at no step. Once the version is computed it bumps it as above, then
carries the bump commit and the commits of the record `main` holds beyond its
remote by one record-pull-request, as `fgraph record push` does, the bump commit
being the one commit outside the record it takes and counted with them; only
then is the tag made, on the head of `main`, which is the merge commit of that
pull request and so a commit the remote `main` holds, and pushed. With
`delivery.push = false` and no bump it pushes nothing, as before the key. The
note of a passing install is committed on `main` and waits there for the next
record-pull-request, `main` not pushed:

```sh
fgraph release --yes
# bumped to 0.2.0 at 3becb1b
# carried 2 commits of the record to main by its record-pull-request https://dev.azure.com/org/Proj/_git/project/pullrequest/8 at 7c2e9f1
# tagged v0.2.0 at 7c2e9f1
# pushed v0.2.0 to origin
# installed: make install passed
# the note of the install of v0.2.0 waits on main for fgraph record push
```

Such a release is refused with exit 2 once its plan is made and before anything
is bumped, tagged or pushed: where no tracker is set, naming `tracker.name`;
where `delivery.bump` is set and `delivery.push = false`, since `fgraph record
push` never carries a bump commit, naming `delivery.push`; and where `main`
holds beyond its remote a commit that changes a file outside the record and is
no bump of that version an earlier run made, named as `fgraph record push`
names it. A bump an earlier run made is a commit with the subject of the bump
whose files the command of `delivery.bump`, run with the version in a worktree
of its parent, makes exactly: one that changes one more file is refused. A plain
`fgraph release` prints its plan as before; under `delivery.approver =
developer` the command it names to run again holds `--approved` (below).
Under `development.approver =
developer` the merge of the pull request on the host is the approval: the
release bumps, opens the record-pull-request, ends with the line that asks the
developer to merge it with a merge commit and the one that names the command
that tags, exit 0, and tags, approves, completes and waits for nothing; the
command it names, run once the developer merged the pull request, tags:

```sh
fgraph release --yes
# bumped to 0.2.0 at 3becb1b
# merge the record-pull-request https://dev.azure.com/org/Proj/_git/project/pullrequest/8 with a merge commit: a squash or a rebase leaves main holding its commits, which the next record-pull-request carries again
# the record-pull-request https://dev.azure.com/org/Proj/_git/project/pullrequest/8 is open: 2 commits wait for its merge -- v0.2.0 is not tagged, run fgraph release --version v0.2.0 again once it is merged
```

The refusals, before anything is bumped:

```sh
fgraph release --yes
# fgraph: error: v0.2.0 is not tagged, nothing is bumped: fgraph record push carries the commits of the record alone: 9b1c2d3 docs: write a note changes notes.txt -- nothing is pushed and no record-pull-request is opened
fgraph release --yes
# fgraph: error: v0.2.0 is not tagged: delivery.main = "pull-request" carries a bump commit by a record-pull-request alone, and delivery.push is false -- run fgraph config set delivery.push true
```

A record-pull-request not merged within the bound of `fgraph record push` leaves
the version bumped and untagged: the release ends with `the record-pull-request
URL is open: N commits wait for its merge -- vX.Y.Z is not tagged, run fgraph
release --version vX.Y.Z again once it is merged`, exit 0. That command run
again makes no second bump commit -- the bump of the earlier run is told by its
subject and its files, and the bump changes no file then -- takes up the same
pull request, or finds it merged, and tags. A carry that git, the tracker, a key
or a token refuses after the bump keeps the lines said before and exits 2,
naming that command; a push of the tag refused keeps them too, runs the install
as after a push taken and exits 2, saying the tag is made and not pushed:

```sh
fgraph release --yes
# bumped to 0.2.0 at 3becb1b
# the record-pull-request https://dev.azure.com/org/Proj/_git/project/pullrequest/8 is open: 2 commits wait for its merge -- v0.2.0 is not tagged, run fgraph release --version v0.2.0 again once it is merged
fgraph release --version v0.2.0
# delivery.bump changed no file
# carried 2 commits of the record to main by its record-pull-request https://dev.azure.com/org/Proj/_git/project/pullrequest/8 at 7c2e9f1
# tagged v0.2.0 at 7c2e9f1
# pushed v0.2.0 to origin
# fgraph: warning: nothing was installed: install: off -- fgraph config set delivery.install COMMAND
```

Under `delivery.approver = "developer"` the release is run with `--approved`,
and the command it names to run again holds it, since it is refused without it:

```sh
fgraph release --yes --approved
# the record-pull-request https://dev.azure.com/org/Proj/_git/project/pullrequest/8 is open: 2 commits wait for its merge -- v0.2.0 is not tagged, run fgraph release --version v0.2.0 --approved again once it is merged
```

### fgraph tracker

`fgraph tracker` keeps the items of the record in step with their counterparts in a tracker: it plans them, pushes them, lists what changed there and pulls it.

#### fgraph tracker plan

`fgraph tracker plan` prints, for each item, what its counterpart in the tracker would take. `tracker.name` names the tracker the record mirrors its items in, `azure-devops`
alone; left out it is none, and no tracker is set. `fgraph tracker plan` prints,
one line per Feature and work item and per Risk, its id and what its counterpart in the tracker
would take, and makes no call to the tracker and reads no token unless
`tracker.team` is set and `tracker.area` or `tracker.iteration` is unset. With no
tracker set it exits 2 naming `tracker.name`, and prints no line. The tool tracker_plan of
`fgraph mcp` takes only the directory and answers what the command prints:

```sh
fgraph tracker plan
# fgraph: error: no tracker is set: set tracker.name with fgraph config set
fgraph config set tracker.name azure-devops
fgraph tracker plan
# fgraph: error: no type is set for F-0001, a feature: set tracker.type-feature
fgraph config set tracker.type-feature Epic
fgraph config set tracker.type-story Issue
fgraph tracker plan
# F-0001	Epic	To Do	-	Proj	Sprint 1
# S-0001	Issue	Doing	story	Proj	Sprint 1
```

With `tracker.team` set and `tracker.area` or `tracker.iteration` unset, the plan
reads the team's default area and its iteration, shows them in those
columns, and ends with a line each saying where the value came from, `(tracker.area)`
for a key that is set, which wins, or `(tracker.team NAME)` for the team; a value
the team gives none for is printed as `-`. It then needs the token as a push does
and exits 2 naming `tracker.token-file` when none can be read, printing no line:

```sh
fgraph config set tracker.team my-team
fgraph tracker plan
# F-0001	Epic	To Do	-	Proj\Team	Proj\Sprint 4
# area: Proj\Team (tracker.team my-team)
# iteration: Proj\Sprint 4 (tracker.team my-team)
```

The Features come first, then the work items by id; the columns are separated by
a tab, the second the type under `tracker.type-KIND`. A kind of the record with
no type refuses the whole plan: exit 2 naming its key, and no line printed; a Risk is a kind
of the record here, so its key is `tracker.type-risk` (S-0324).

`tracker.state-backlog`, `-in-progress`, `-completed` and `-removed` name the
state of the counterpart of an item in each bucket, as `To Do`, `Doing`, `Done`
and `Removed`; a blocked item is in `in-progress`. The third column of the plan
is that state, and a bucket the plan needs with no state refuses it as an
unmapped kind does, naming `tracker.state-BUCKET`.

`tracker.tag-feature`, `-story`, `-bug`, `-spike`, `-upkeep` and `-risk` name the tag
the counterpart of an item of that kind carries, as `story` for a Story. The
fourth column of the plan is that tag, and `-` when the key is unset: an unset
tag is never refused.

`tracker.area` and `tracker.iteration` name the area path and the iteration path
every counterpart of the record is put in, one value each for the whole record,
as `Proj` and `Proj\Sprint 1`, in the backslash form of Azure DevOps. They are
the fifth and sixth columns of the plan, `-` when unset, and the plan never
refuses an unset one; the push does, unless `tracker.team` is set.

`tracker.team` names the Azure DevOps team whose board shows the counterparts,
as `my-project_team`. With it set, a push reads the team's default area and its
iteration, before any counterpart is created, and puts the counterparts there
wherever `tracker.area` or `tracker.iteration` is unset; a key that is set wins.
The iteration is the team's current one; a team with none takes the
`defaultIteration.path` of its settings (`GET {org}/{project}/{team}/_apis/work/teamsettings`),
else the `backlogIteration.path` of them, and the settings are read only then.
With both keys set, or with no team, nothing is read. A team that gives no area
or no iteration for a key left unset refuses the push, exit 2, naming the key
and the team. `fgraph tracker drift` and `fgraph tracker pull` read the
counterparts under `tracker.area`, else the team's area (the team read once, and
only when the area is unset), and refuse, exit 2, naming `tracker.area` and the team
when neither gives one; they need no iteration. `tracker.team` is a free text,
none when unset; `config_set` refuses it as the developer's to set, so the
developer sets it with `fgraph config set tracker.team VALUE`, and
`tracker.tag-new` is the key an agent may set.

`tracker.organization` and `tracker.project` name the organization of Azure
DevOps and the project of it the counterparts are in; the plan does not read
them. `tracker.token-file` names the file the token of the tracker is read
from, `~` expanded; it is the developer's to set, so config_set of fgraph mcp
refuses it, and the token is never printed nor kept in the record.

`tracker.type-feature`, `-story`, `-bug`, `-spike`, `-upkeep` and `-risk` name the type
the counterpart of an item of that kind takes in the tracker, as `Epic` for a
Feature and `Issue` for a Story; each is a free text, never checked, and none
when unset. `fgraph config unset tracker.type-upkeep` returns one to none.

A record that sets a tracker and holds a Risk, or files one later, needs `tracker.type-risk` as it
needs the type of any kind it holds: with the key unset, `fgraph tracker plan` and `fgraph
tracker push` are refused, exit 2 naming `tracker.type-risk`, until it is set; that holds for a
record of 0.60.0 whose push warned and left its Risk out. An unset `tracker.tag-risk` is never
refused: the counterpart has no tag. An fgraph of 0.60.0 or older does not know the two keys and
refuses every command on a record whose configuration holds either, so a team that shares the
record updates fgraph before one of them sets a key.

A Risk has a counterpart in the tracker as a Story has (S-0324): `fgraph tracker plan` and `fgraph
tracker push` take it with the type `tracker.type-risk` names and the tag `tracker.tag-risk`
names, both none until set, so a record with a tracker and a Risk sets the type before the plan
or the push is accepted, and an unset tag prints `-`. The counterpart holds the title and the
description of the Risk, as that of a Story; its trigger, impact and response are not sent. Its
parent is the counterpart of the Feature the Risk is under, and no link is made of what it
depends on or of an item filed during it. The push names the Risk in its file, and a second push
writes nothing. Its state is the one the mapping gives its bucket: Backlog, started (Doing) and
blocked (the blocked tag), completed with any of the four answers, and removed, which `fgraph
start`, `block`, `unblock`, `land`, `complete` and `remove` step as for a Story; a Risk
completed with no commit, never started, is created or stepped to the completed state all the
same. `fgraph tracker drift` and `fgraph tracker pull` read its title, description, state and
blocked tag as those of a work item; a new counterpart of the type of the Risk is listed with no
`fgraph add` line, since `fgraph add risk` takes no external name. A Risk with a counterpart
lands through a pull request as a Story does, and one with none is refused, `R-0001 cannot land
through a pull request: it has no counterpart in the tracker -- run fgraph tracker push first`.

#### fgraph tracker push

`fgraph tracker push` creates the counterpart of each Feature and work item in
the tracker, with the type, state, tags, area and iteration the plan prints, the
title of its item and its description, sent empty when the item has none. The Features are created first, so a work item is created
under the counterpart of its Feature; an item in progress, completed or removed
takes its mapped state in that same run. It prints one line per counterpart
created, its id, a tab and the external name the tracker gave it:

```sh
fgraph tracker push
# F-0001	AB#1
# S-0001	AB#2
```

A record holding an external name that is no counterpart of its tracker is refused before the tracker is opened: exit 2, one line naming each such item with its name, the Features first, for azure-devops `S-0002: external name "Some title" is no counterpart of azure-devops, which takes AB# and a number`, and nothing is created, written or committed.

Who pushes is the key `tracker.approver`: under `agent`, its default, a session
may push with the tool tracker_push of `fgraph mcp`, which runs this command and
answers its lines; under `developer` the tool refuses with exit 2 and creates
nothing, its one line `fgraph: error: fgraph tracker push cannot push for a
session: tracker.approver = developer -- the developer runs fgraph tracker push
on the command line`. The command typed on the command line pushes under either
value. The developer alone sets the key, since the tools config_set and
config_unset refuse it. `fgraph land` pushes nothing of its own.

Each item created keeps that name as its external name, which `fgraph show`
lists, and the push commits the files of those items in one commit of the
record.

The push also keeps what it last wrote of each counterpart in
`.fgraph/tracker-last.toml`, a table per external name holding the `title` the
counterpart was created with, the `state` of its last step and `blocked`, `"yes"`
or `"no"`, whether its item was blocked then, committed in the same commit, also
when a push fails midway. A second push changes no file and
makes no commit; a file that is no TOML is refused with exit 2 naming it.

A started work item has its Tasks written in its worktree, so its name is
written in the file that worktree holds, one commit of its branch made before
the commit of main (B-0162): `fgraph show S-0001` prints `external name AB#2` on
`main` and in the worktree, a second push creates nothing and moves neither
`main` nor the branch, a move in the worktree brings the counterpart in step,
and the landing brings the name to the file of `main`.

The push runs on `main` alone, as `fgraph release` does: run in the worktree of
a work item it exits 2 naming `main`, before the tracker is opened, so it
creates no counterpart and makes no commit:

```sh
fgraph tracker push
# fgraph: error: fgraph tracker push runs on main, in /src/project: /src/project.worktrees/S-0001-first is on wi/S-0001-first
```

A tracker that refuses or fails midway ends the push with exit 2 naming the
failure and the items whose names were kept: the names got before it are
written and committed all the same, and the next run creates only the items
left, under the names their Features already hold, so no counterpart is made
twice:

```sh
fgraph tracker push
# fgraph: error: POST https://dev.azure.com/org/P/_apis/wit/workitems/$Issue returned 503 -- the names of the counterparts created are kept: F-0001
```

An item that has an external name has its counterpart already: a push brings it
in step, reading the counterpart and writing its state, or its kind tag and its
blocked tag (`tracker.tag-blocked`), only where they differ and keeping any tag
a person put on it. So after a move of an item a push sends its state, and a
second run creates nothing, writes nothing, prints nothing, exits 0 and makes
no commit; a work item added later is created under the name its Feature holds.
A failure of the tracker while bringing a counterpart in step ends the push with
exit 2 as a failed create does. A push steps a counterpart in one of three states: the
one its item implies, the one the push last wrote, or one fgraph sent after that and
before the one the item implies. An item last written To Do and now completed may so
be in Doing, since `fgraph start` sent Doing. An item last written Done is not
stepped from Doing: a person moved it back. A counterpart in a state that the bucket
of its item lists, as In Review under `tracker.state-in-progress-also`, is in step: the
push leaves it in that state, writes its tags and prints nothing. `.fgraph/tracker-last.toml`
keeps the state the push wrote, not the one it left. The list of each bucket whose state
the push accepts is accepted as well, so a counterpart last written Doing and moved by
a person to In Review is stepped on to Done when the item is completed, as one still in
Doing is. The list of the bucket the item implies now is never written over. Any other state is a drift, as
`fgraph tracker drift` lists it, a removal made in the tracker for instance. The
counterpart is left as it is: nothing is written to it, its last-written value is
kept so it stays a drift for `fgraph tracker pull`, and one line on the error output
names it, the exit staying 0:

```sh
fgraph tracker push
# [WARN] S-0001 AB#3 left as it is: it is Removed in the tracker, the record implies Doing -- fgraph tracker pull resolves it
```

A counterpart the tracker does not hold is named as gone. Azure DevOps answers 404 to the read
of a work item that was deleted and to one the token cannot read, so the push says neither. It
prints one line for the item, steps the counterparts after it, creates nothing in its place and
keeps the name on the item. The line comes at every push while the counterpart is gone, also for
a completed or a removed item. The exit stays 0:

```sh
fgraph tracker push
# [WARN] S-0002 AB#2 gone: the tracker does not hold it, deleted or out of reach of the token -- nothing is created in its place
```

`.fgraph/tracker-last.toml` keeps what it held of that counterpart. A wrong organization or
project answers 404 to every read as well. So a push whose steps the tracker held none of, with
two or more counterparts named before the push, ends with exit 2 and one line that tells to check
`tracker.organization` and `tracker.project`. It prints no line for each counterpart then. What
the push created before is kept and committed. A counterpart the push created counts as held only
when its step found it. When another step fails after a counterpart is gone or left as it is,
the push prints their lines, then the failure, and exits 2. Any other answer, a refused token, a
status other than 404 or a failure to reach the tracker, ends the push with exit 2 as before. A
move whose step meets a gone counterpart stands as it does for any failure, with the line that
the tracker was not reached.

A push that would create a counterpart while git has no identity to commit with exits 2
with the one line of a refused commit before it creates anything, so the tracker is left as it
was.

A move of a work item, `fgraph start`, `block`, `unblock`, `complete`, `land` or
`remove`, brings its counterpart in step in the same run, after the move is
written and committed: the counterpart takes the state the mapping gives the
bucket of the item, a blocked item as the tag `tracker.tag-blocked` (by default
`blocked`) on it; a Feature that a move starts, completes or removes is brought
in step too. The tracker is never allowed to undo the move: when it is not
reached, or the token or the mapping is refused, the move stands, the command
exits 0 and one line on the error output names the items left behind, and the
next `fgraph tracker push` brings them in step. A move needs `tracker.organization`,
`tracker.project` and the token file alone, never `tracker.area`, `tracker.iteration` or
`tracker.team`, and reads no team:

```sh
fgraph start S-0002
# [WARN] tracker not reached: S-0002 -- fgraph tracker push brings them in step: PATCH ... returned 503
```

A move steps a counterpart only while its state in the tracker is the one its item
implies now, the one the push last wrote, the one it implied before the move, or one
fgraph sent after the last write and before the one the item implies now. One case
cannot be told apart from that: a person who moved the item to Doing by hand before
fgraph wrote that state. A counterpart in a state that the bucket of its item lists
is left in it, its tags written; one in a state that the bucket of the item before the
move lists is stepped on to the state of the bucket now. A counterpart in any other
state, a removal made in the tracker for instance, is left
as it is: nothing is written to it, the move stands, the exit stays 0 and one line
names it, so `fgraph tracker pull` resolves it:

```sh
fgraph block S-0001 --reason stuck --waiting-on me
# [WARN] S-0001 AB#3 left as it is: it is Removed in the tracker, the record implies Doing -- fgraph tracker pull resolves it
```

A changed item whose external name is no counterpart of the tracker is not stepped: one
line names it and why, the exit stays 0, and the other items of the move are stepped as before.

A record with no `tracker.name` makes no call.

#### fgraph tracker drift

`fgraph tracker drift` prints what was changed in the tracker since the record
last wrote it, one tab-separated line per drift: the id of the item, its
external name, the field (`title`, `description` or `state`), its value in the
record, its value in the tracker, who changed it there and when, the time in
the zone of `time.zone`. A counterpart under `tracker.area` that no item names
is listed as `NAME`, a tab, `new`, a tab, its title, a tab and its `fgraph add`
line, the line `fgraph tracker pull` prints for it, only when it carries the
tag `tracker.tag-new` names (`fgraph` unless set), matched whole as Azure DevOps
keeps tags (`a; b`), so `fgraph2` and `FGraph` do not match; a counterpart in
a state read as removed is none; a person opts an item in by tagging it, and the
other items of a shared area are never listed. An item in Backlog or started
whose counterpart the read of the area did not return is listed as its id, a
tab, its external name, a tab and `gone`, after the drifts and before the new
items. The read cannot tell a counterpart deleted from one moved out of the
area, so the line says neither. A completed or removed item is not judged: a
team may archive its counterpart, and the line would come at every run. A
`tracker.area` changed to another area prints the line for every open item,
since none of their counterparts is in the new area:

```sh
fgraph tracker drift
# S-0002	AB#2	title	Export CSV	Export the CSV	Ada	2026-12-11 12:00
# F-0001	AB#1	state	Doing	To Do	Ada	2026-12-11 12:05
# S-0003	AB#4	gone
# AB#9	new	Made by hand	fgraph add story --given TODO --when TODO --then TODO --description 'what it is' --external-name 'AB#9' -- 'Made by hand'
```

A value of the tracker is a drift only when it differs from what the record
implies now and from what `fgraph tracker push` last wrote of it
(`.fgraph/tracker-last.toml`), so a move of the record not yet pushed is none;
a state that `tracker.state-BUCKET-also` lists for the bucket of the item is the state
the record implies, so a counterpart moved from Active to In Review is no drift while
both are read as in progress, and a state of another bucket, or one no key names, is.
The list of a bucket the push accepts is no drift either, as it is no warning of the
push: after a completion the tracker did not take, a counterpart last written Doing and
moved to In Review is in step;
a description is compared as the plain text a take makes of it (its lists and
links kept, see below). Of the tags, only
the one `tracker.tag-blocked` names is a drift, listed as the field `blocked`,
`no` then `yes` for the tag a person put on, the entries split on `;` and
matched whole, so `blocked-later` is none; a block made in the record, its tag put on or not yet, is none, since
`.fgraph/tracker-last.toml` keeps the flag last pushed (S-0286). With nothing changed it prints `the record and the tracker are in step`
and exits 0. It writes nothing, in the record or in the tracker, takes no lock
and makes no commit; it runs on `main` alone, as the push does, and exits 2
naming the key or the failure when a key it needs is unset, the token is
refused or the tracker is not reached.

It refuses as the plan refuses, before any call to the tracker: a kind with no
type or a bucket with no state exits 2 naming its key, and nothing is sent;
then so does the first of `tracker.organization` and `tracker.project` left
unset, and an area neither `tracker.area` nor the team gives, with no line printed; then
`tracker.token-file` unset, or naming a file missing or empty, exits 2 naming
the key and the path. A token the tracker refuses exits 2 naming the key and
the path too; no item file changes and no commit is made. It takes the lock of the record; the plan does not.
The tool tracker_drift of `fgraph mcp` takes only the directory and answers what the command prints.

#### fgraph tracker pull

`fgraph tracker pull` resolves each title and description edited in the
tracker, the drifts `fgraph tracker drift` lists of those two fields, by
`tracker.resolution-text`: `ask` by default, `tracker` or `record`. It reads
the counterparts before any write, under `tracker.area` or else the area of
`tracker.team`, and refuses as the drift does when neither gives one, then prints one tab-separated line per item
taken or put back -- the id, the external name, `taken` or `put back`, and the
fields -- then each drift asked as a block of its two values, in the style of a
git conflict: a head line with the id, the external name, the field and who
changed it in the tracker and when, the line `<<<<<<< record`, the value of the
record, the line `=======`, the value of the tracker and the line
`>>>>>>> tracker`. The blocks of an item come in the order title, description,
state, blocked, and a value of several lines is printed whole. Under the blocks
of each item stand, once, the two commands that answer it, `keep the record:
fgraph tracker pull ID --keep` and `take the tracker: fgraph tracker pull ID
--take`; an item `--take` answers no drift of, as a start or a completion made
in the tracker, gets the `--keep` line alone, and the `--take` line of an item
it answers one drift of and leaves another ends `(leaves the state asked)`, that
of a removal `(removes ID from the record)`. The asked part ends with a line that
counts the items, `2 items asked: S-0001, S-0002`. Then the line of each
counterpart gone, as the drift prints it, or
`the record and the tracker are in step` with none; `fgraph tracker drift`
keeps its one tab-separated line per drift. A counterpart gone is only
listed: under every resolution nothing is written for it, in the record or in
the tracker, and the item stays as it is:

```sh
fgraph config set tracker.resolution-text tracker
fgraph tracker pull
# S-0001	AB#3	taken	title, description
# S-0002	AB#4	taken	title
```

Under `tracker` the item takes the title and the description of its
counterpart and keeps its id and its bucket; a description is taken as plain
text, `br` and `/div` read as line ends, a `p` after a line as one blank line,
each `li` of a `ul` or `ol` as a line starting `- `, and a link with an `href`
as `text (url)`. An item in Backlog is amended as
`fgraph amend` does; a started one with a deviation naming the counterpart,
who changed it there and when, in the zone of `time.zone`; a started work item
whose Tasks are written in its worktree is amended there, one commit of its
branch, as the push writes its external name. A completed or removed item keeps
its text, and its drift is listed as asked. Under `record` each counterpart is
put back to the title and the description of its item, one write of the two
fields. Under either, `.fgraph/tracker-last.toml` keeps the `title` and the
`description` last written, in one commit with the item files, kept also when a
put back fails midway; that failure then exits 2 naming the counterparts put
back. A commit git refuses puts the file back as it was, so the drift stays listed. Under `ask` nothing is written, the drifts are listed, and `fgraph tracker
push`, which writes no title or description of a counterpart once created,
leaves them alone until they are answered.

Each counterpart under the area that no item names, tagged `tracker.tag-new` (by
default `fgraph`, an entry matched whole), is listed after the other lines, under
every resolution and with ids, and nothing is written for it: its external name,
`new`, its title and a ready `fgraph add` line, tab-separated. The kind of the
line is read from the type and the tags of the counterpart: a type the mapping
gives to one kind is that kind; a type shared by several (`Issue`) is told apart
by exactly one kind tag held (`tracker.tag-story` and the like), else it is a
Story; a type no kind maps gives the line with no add line. A counterpart in the
state `tracker.state-removed` names, or in one `tracker.state-removed-also` lists, is
not listed. The parts of the criterion are
`TODO`, to fill before the line is run:

```sh
fgraph tracker pull
# AB#9	new	Made by hand	fgraph add story --given TODO --when TODO --then TODO --description 'what it is' --external-name 'AB#9' -- 'Made by hand'
```

For a Spike the description ends with each of the lines `falsified by:` and
`budget:` its text lacks, each with no text after the colon, to fill before the
line is run; `fgraph add spike` refuses the line until then.

Once that line is run, the item names the counterpart, so the next pull lists
nothing for it and the next push creates no second counterpart.

An item of the tracker that no item of the record names is an outside item.
`fgraph tracker pull` lists each one in the state `tracker.state-in-progress`
names or in a state `tracker.state-in-progress-also` lists, after the new items:
its external name, `outside`, its type, its state and
its title, as the tracker gives them, tab-separated. fgraph maps neither the type
nor the state and writes nothing to the tracker or the record for it. It keeps each
one it read in progress in `local/outside.toml`, a file outside git (`fgraph init` adds `/local/` to the `.gitignore` of the repository), with the time of
the read, under every resolution and in no commit. One in any other state is not
listed, and one tagged `tracker.tag-new` is listed by its add line, as above:

```sh
fgraph tracker pull
# AB#7	outside	Impediment	Doing	Outside work
```

A team whose process has more than one state for work in progress, as Agile with
`Active` and `Resolved`, lists the others beside the one fgraph writes:

```sh
fgraph config set tracker.state-in-progress Active
fgraph config set tracker.state-in-progress-also "Resolved, In Review"
fgraph tracker pull
# AB#7	outside	Issue	In Review	Outside work
```

`tracker.state-in-progress` stays the one state fgraph writes for an item in
progress. A counterpart in any state of the list is read as in progress, so it is no
drift. The other three buckets have a list of their own, `tracker.state-backlog-also`,
`tracker.state-completed-also` and `tracker.state-removed-also`, read the same way. A
state is compared as written, with its case. A state of a list that a `tracker.state-*` key or another list names is
refused, whichever of the two is set last, naming both keys and changing nothing;
two `tracker.state-*` keys may name one state, and a counterpart in it is in step for an
item of either bucket, a completed one or a removed one. A name in the list is not blank; a name that holds
a comma cannot be listed. An fgraph of an earlier release refuses every command in
a record that holds one of these keys, naming it as no key of the configuration.

A counterpart moved to the state `tracker.state-removed` names, or to one
`tracker.state-removed-also` lists, is asked, as any
other state is:

```text
S-0002  AB#3  state  changed in the tracker by Ada on 2026-12-11 10:00
<<<<<<< record
To Do
=======
Removed
>>>>>>> tracker
keep the record:   fgraph tracker pull S-0002 --keep
take the tracker:  fgraph tracker pull S-0002 --take  (removes S-0002 from the record)

1 item asked: S-0002
```

Under `ask` nothing is written for it: the item stays as it is. Under `tracker`,
set in the configuration or given as `--resolution tracker`, the pull removes
its item on `main`, as `fgraph remove` does, in the same commit as
`.fgraph/tracker-last.toml`: an item in Backlog, a started work item, whose
branch then goes or is left as `fgraph remove` says it, or a Feature the record
lets go with its work items in Backlog. Its reason names the counterpart, who
moved it and when, `AB#3 was moved to Removed in the tracker by Ada at
2026-12-11 10:00`, and the pull prints `S-0002	AB#3	removed	state`; a drift of
the text of that item is dropped. Under `record` the counterpart is stepped
back to the state of its item, as below. With ids given, the removal of an item
not named is listed as asked and the item stays as it is (S-0286), and
`fgraph tracker pull S-0002 --resolution tracker` removes that item alone.

A state the record cannot take, as a counterpart moved to `Done`, never moves
its item, since a completion holds its commit. Under `ask` and `tracker` it is
listed as asked, as the block below with the `--keep` line alone, since `--take`
answers no such drift:

```text
S-0002  AB#3  state  changed in the tracker by Ada on 2026-12-11 10:00
<<<<<<< record
To Do
=======
Done
>>>>>>> tracker
keep the record:   fgraph tracker pull S-0002 --keep

1 item asked: S-0002
```

Nothing is written for it; under `record` the counterpart is stepped back to
the state and the tag of its item, as a push steps it, the pull prints
`S-0002	AB#3	put back	state`, and `.fgraph/tracker-last.toml` keeps the state
and the flag put back. A state kept under `tracker` or `ask` is stepped back by
the next push or move of the item.

The tag `tracker.tag-blocked` names, put on the counterpart of a started work
item, blocks it under every resolution, its reason `AB#2 was tagged blocked in
the tracker by Ada at 2026-12-11 10:00`, waiting on `the tracker`, written in
the file its worktree holds, one commit of its branch, as the push writes its
external name; the pull prints `S-0001	AB#2	blocked	blocked`. The tag taken off
unblocks it at the next pull, `S-0001	AB#2	unblocked	blocked`. A block made in
the record is no drift, its tag put on or not yet, so it is left blocked; the
tag on an item in Backlog, a completed one or a Feature is listed as asked,
and put back under `record` as a state is.

A drift is answered item by item: `fgraph tracker pull ID ... --resolution
tracker|record` answers the drifts of the items given alone, by the resolution
given, and lists the drift of every other item as asked. `--resolution`
overrides `tracker.resolution-text` for the run, for every item when no id is
given; an id given alone is answered by the key. `ask` is no answer, so
`--resolution ask`, like any other word, exits 2 with nothing written.
`--keep` is another way to write `--resolution record` and `--take` another way
to write `--resolution tracker`, for every drift those answer, a removal
included; two of `--resolution`, `--keep` and `--take` together exit 2 with
nothing written. A start or a completion made in the tracker is answered by
`--keep` alone, as by `--resolution record`; `--take` leaves it listed:

```sh
fgraph tracker pull S-0001 --resolution tracker
# S-0001	AB#3	taken	title
# S-0002  AB#4  title  changed in the tracker by Ada on 2026-12-11 12:00
# <<<<<<< record
# Later
# =======
# Later, by hand
# >>>>>>> tracker
# keep the record:   fgraph tracker pull S-0002 --keep
# take the tracker:  fgraph tracker pull S-0002 --take
#
# 1 item asked: S-0002
fgraph tracker pull S-0002 --take
# S-0002	AB#4	taken	title
```

The refusals of two answer words together and of `--resolution ask` are the errors of the
parser, printed as these lines to the error output, with exit status 2:

```sh
fgraph tracker pull --keep --take
# fgraph tracker pull: error: argument --take: not allowed with argument --keep

fgraph tracker pull --resolution ask
# fgraph tracker pull: error: argument --resolution: invalid choice: 'ask' (choose from 'record', 'tracker')
```

An answer given for an id with no drift to answer exits 2 with the line `fgraph: error: S-0099 has no drift to answer: fgraph tracker pull lists the items asked` and writes nothing; with two ids, one of them with no drift, the whole call is refused.

It runs on `main` alone and takes the lock of the record. A key it needs unset,
a token refused or a tracker not reached exits 2, with no item file changed.
`tracker.resolution-text` is the developer's to set: the tool `config_set` of
`fgraph mcp` refuses it, since under `record` fgraph overwrites a text other
people wrote in the team's tracker.

The tool tracker_pull of `fgraph mcp` runs the command in the process of the server, as a
write. It takes `ids`, the items to answer (none by default), and `answer`, `keep` or `take`,
and runs `fgraph tracker pull`, with `--keep` or `--take` before the ids. With no argument it
lists the drifts asked, as the command prints them, and with no `answer` it follows
`tracker.resolution-text`, which the developer alone sets, so under `record` or `tracker` a call
with no argument answers every item as the command does. It refuses, as an error of the tool and
with nothing written, an `answer` with no id, "refused: an answer needs the id of an item; an
answer for every item is the developer's", and an `answer` that is neither `keep` nor `take`. It
refuses too an id that begins with a dash, as `--take` or `-h`, since the command would read it as
a flag: "refused: ID is no id of an item: an id does not begin with a dash", the rule of every
tool (see fgraph mcp).

### fgraph record

`fgraph record` holds one command, `fgraph record push`, which carries the commits of the record to the remote `main`.

#### fgraph record push

`fgraph record push` carries the commits of the record on `main` to the remote. `[delivery] main` says how the remote `main` takes the commits of `main`:
`push`, the default, or `pull-request`, where a policy of the host refuses every
direct push of `main`. Under `pull-request`, with a tracker set and
`development.approver = agent`, `fgraph record push`, run on `main`, carries the
commits `main` holds beyond its remote by one record-pull-request: it catches
`main` up, pushes it to the branch `fgraph/record` of the remote, opens a pull
request to `main` linked to no work item, approves it, completes it with a merge
commit (`noFastForward`, so `main` then holds nothing its remote lacks) and catches
`main` up again. It prints one line and exits 0; with nothing to carry it opens no
tracker and says so. Under `push` it is refused with exit 2, naming the key and the
command that sets it, and so it is with no tracker, naming `tracker.name`, and off
`main`. Under `development.approver = developer` the merge of the pull request on the
host is the approval: it pushes `main` to `fgraph/record`, opens the pull request or
takes up the open one (the push brings the later commits to it), approves, completes
and waits for nothing, prints one line that asks the developer to merge it with a merge
commit and one that names it as open, and exits 0; run again once it is merged it says
nothing is left to carry, and where the host deleted the branch at the merge a later
commit of the record is carried by a new pull request. The key is the developer's to set:
`config_set` of the tools refuses it. It carries the commits of the record alone:
after the fetch, before anything else, a commit `main` holds beyond its remote
that changes a file outside the record folder (the folder `git config
fgraph.record` names, where it names one) is refused with exit 2, one line per such
commit, `main` not moved and no tracker opened. A commit that changes no file, as the
merge made by the catch-up does, is carried and not counted: `carried N commits of the
record` and `N commits of the record wait` count the commits that change a file.

Once completed, the pull request is read again every 10 s, for at most 30 reads
and no longer than 300 s, a completion a policy refused asked again before each
read: a build the policy requires may take that long, which a landing under a
required build waits for the same way (`fgraph land`, under fgraph land pull-request). Past that bound it prints `the record-pull-request URL is open: N commits
of the record wait for its merge -- run fgraph record push again once it is
merged` and exits 0. The next run takes up that same pull request, opens no second
one, pushes the later commits of the record to `fgraph/record` and carries all. An
abandoned record-pull-request is refused with exit 2, by its url, before anything
is pushed: it is reactivated, never replaced. A push of `fgraph/record` the remote
refuses exits 2 with the words of git and says `fgraph/record is not pushed and no
record-pull-request is opened`.

```sh
fgraph record push
# fgraph: error: fgraph record push carries the commits of the record alone: 9b1c2d3 feat: write the source changes src/app.py -- nothing is pushed and no record-pull-request is opened
```

```sh
fgraph config set delivery.main pull-request
fgraph record push
# carried 3 commits of the record to main by its record-pull-request https://dev.azure.com/org/Proj/_git/project/pullrequest/7 at 5d1e0a2
fgraph record push
# nothing to carry: main holds no commit its remote lacks
```

## Setting up

### fgraph init

`fgraph init` makes the record: with `--dir PATH`, the record at the path, the same
path every later command is given; else with the key `fgraph.record` set, the
folder the key names; else `.fgraph/` in the directory it runs in. A path given
makes the record at the path, as every other command reads `--dir`: it is refused
when the path is a directory already (`--dir PATH is a directory already: fgraph
init makes the record at the path --dir names, so name one that is not there`),
and when its parent is no directory (`--dir names PATH, but PARENT is no
directory`). It prints the record it made. It writes a `config.toml` that holds every key of the
configuration, each default commented out under a line saying what it is for, and in a
git work tree it commits that file as `fgraph: make the record`.

In a git work tree it also keeps `local/`, the folder beside the record that holds the inbox and
the snapshot of `fgraph tracker pull`, out of git. It adds the line `/local/` to the one
`.gitignore` at the root of the repository, and makes that file when there is none. The line is
added once: a `.gitignore` that ignores `local/` already is left as it is, and a second
`fgraph init` is refused as above and writes nothing. Every other line is kept as it was. A
global ignore file and `.git/info/exclude` do not count, since the rest of the team does not
read them. A `.gitignore` with changes not committed, or that git does not track yet, gets the
line but is not committed, and `fgraph init` says so in one warning. A `.gitignore` that is a
symbolic link, or that cannot be written, is left as it is. A `local/` that is a symbolic link
gets no line either; one warning names it, unless the `.gitignore` ignores the link already,
and then nothing is said. The exit status stays 0. A commit that git refuses
puts the `.gitignore` back as it was. Nothing is added outside a git work tree, or where git
ignores the record. A `local/` that git tracks already still gets the line, with no warning.
A repository that holds a record already is refused, so it gets no line: add `/local/` to its
`.gitignore` by hand.

`fgraph config set` and
`fgraph config unset` write the same file: a key that is set is uncommented
with its value and every other stays as it was, though a comment of your own in the file
is not kept. A directory that holds `.fgraph/` or `fgraph/` is
refused, exit 2, naming it, and nothing is written, so a record is left as it is. It is the one command that runs
with no record:

```sh
fgraph init
# record: /path/to/project/.fgraph
# gitignore: added /local/ to /path/to/project/.gitignore
# fgraph delivery prints what each command of the record runs

fgraph --dir path/to/record init
# record: path/to/record
# fgraph delivery prints what each command of the record runs
```

A repository that holds a `.board/` of board 1 keeps it whole as an archive: it
runs `fgraph init` beside it, points the record at it, and asks for an id of the
old board, which `fgraph show` answers by naming the archive and the item file
that holds it:

```sh
fgraph init
fgraph config set archive.board .board
# set archive.board = ".board"

fgraph show W-123
# fgraph: error: W-123 is in the archive of board 1 at /path/to/project/.board -- read its file: /path/to/project/.board/items/W-123.md
```

The open work is filed by hand with `fgraph add`; fgraph reads and writes no
file of the old board, and `fgraph show` alone answers an E-, W- or T- id so.
`fgraph show T-nnnn` prints a Task the record holds -- its work item, title,
expected output, check and state -- and names the archive only for an id the
record does not hold (B-0061).

### fgraph config

`fgraph config` shows the configuration of the record, sets a key and takes a setting back with unset. A record is layered by its configuration, the file `.fgraph/config.toml`, a
table per layer: the developer's request of 2026-11-21. fgraph keeps the
items and their lifecycle always. The development beside the source code --
the branch and the worktree of a start, the scoping of a branch, the landing
-- is a layer the record turns on:

```toml
[development]
enabled = true
```

A record without the file, or without the key, has the development off. A
start of a Story is then a write as any other: committed on `main`, with no
branch, no worktree and no warning. Its Tasks are written on `main`, it is
completed with `fgraph complete`, and `fgraph land` exits 2 naming the set
that turns the development on:

```sh
fgraph start S-0001
# started S-0001

fgraph land S-0001 --message "feat: land the Stories listed under Backlog"
# fgraph: error: S-0001 cannot land: the development is off -- run fgraph config set development.enabled true
```

The commit is the evidence of the development, so with the development off
`fgraph complete` takes none, of a Task as of a Story, as shown
under fgraph complete.

With `enabled = true` the start, the scoping and the landing are as the rest
of this page shows them: wherever it names a branch, a worktree or a landing,
the record has the development on. The start of a Story is held to `main`
either way, and it alone: no other write is, the reading decided when S-0039
was ordered. The file is no longer written by hand: `fgraph config set
development.enabled true` writes the key, as shown further down with `fgraph
config`, and the record of flowgraph itself holds it. Each key below is shown
as the file holds it once it is set.

The commits of the record are a layer the record turns off:

```toml
[git]
commit = false
```

A record without the file, or without the key, has them on: inside a git work
tree that does not ignore the record, fgraph commits every write of it, as
shown under What a write of the record commits. With `commit = false` no write of the record is
committed: `add`, `amend`, `remove`, `reorder`, `start`, `block`, `unblock`,
`complete` and `config set` leave their files changed in the work tree, with
no commit and no warning, as the write of a record git ignores. Committing
them is then yours:

```sh
fgraph add story "Raise the Stories fgraph lists under Backlog from 0 to 1" \
  --given "a record with no items" --when "a Story is added" \
  --then "fgraph status lists it under Backlog"
# added S-0001

git status --short --untracked-files=all
# ?? .fgraph/items/S-0001.toml
```

The layers build on each other: the branch of a Story carries its record, so
the development needs the commits. A `config.toml` that sets `[development]
enabled = true` with `[git] commit = false` exits 2 naming both keys, whatever
the command:

```sh
fgraph status
# fgraph: error: /src/project/.fgraph/config.toml: development.enabled is true while git.commit is false: the development needs the commits of the record
```

So a landing with the commits off names both sets it takes, in their order:

```sh
fgraph land S-0001 --message "feat: land the Stories listed under Backlog"
# fgraph: error: S-0001 cannot land: the development is off -- run fgraph config set git.commit true, then fgraph config set development.enabled true
```

A `config.toml` fgraph refuses -- a table or a key the configuration does not
have, a value of another type than the key takes, a `parallel` below 1, a
`merge` that is none of its four words, an empty `gate`, a text that is no
TOML -- exits 2 naming the file and the key, whatever the command:

```sh
fgraph status
# fgraph: error: /src/project/.fgraph/config.toml: development.enable is no key of the configuration

fgraph status
# fgraph: error: /src/project/.fgraph/config.toml: development.parallel is 0: it takes a whole number of 1 or more
```

`development.mode` is where a work item is developed: `branch`, the default, or
`trunk`, for a repository whose work tree is the live artifact. On the trunk a
start is committed on `main` and makes no branch and no worktree, one work item
is started at a time, and `fgraph land` is refused:

```sh
fgraph config set development.mode trunk
# set development.mode = "trunk"

fgraph start S-0001
# started S-0001

fgraph complete S-0001 --commit 3e9ae5c
# completed S-0001 at 3e9ae5c

fgraph land S-0001
# fgraph: error: S-0001 cannot land: development.mode = trunk makes no branch to land -- complete it with fgraph complete S-0001 --commit SHA
```

#### fgraph config show

`fgraph config show` lists every key of the configuration with its value. The configuration is shown and set through `fgraph config`, so
`.fgraph/config.toml` is no longer written by hand. `fgraph config show` lists
every key of the configuration, dotted, with its value as the file writes it,
one a line. A key the file lacks is listed at its default, so a record without
the file lists the defaults:

```sh
fgraph config show
# git.commit = true
# development.enabled = false
# development.parallel = none
# development.merge = "merge-commit"
# development.gate = none
# development.driver = "developer"
# development.mode = "branch"
# development.branch_max = none
# development.approver = "agent"
# development.test_paths = "tests/"
# development.shared_paths = "README.md, docs/"
# development.lint = none
# about.regions = "src"
# about.exclude = none
# delivery.push = false
# delivery.tag = "none"
# delivery.bump = none
# delivery.install = none
# delivery.install_at = "landing-and-release"
# delivery.main = "push"
# delivery.approver = "agent"
# limits.started = 3
# limits.agent = none
# archive.board = none
# status.backlog = 5
# status.in-progress = "all"
# status.completed = 5
# status.removed = 5
# status.risks = 5
# status.inbox = 5
# status.outside = 5
# watch.buckets = "backlog, in-progress, completed, removed"
# time.zone = none
# tracker.name = none
# tracker.approver = "agent"
# tracker.type-feature = none
# tracker.type-story = none
# tracker.type-bug = none
# tracker.type-spike = none
# tracker.type-upkeep = none
# tracker.type-risk = none
# tracker.state-backlog = none
# tracker.state-in-progress = none
# tracker.state-completed = none
# tracker.state-removed = none
# tracker.state-backlog-also = none
# tracker.state-in-progress-also = none
# tracker.state-completed-also = none
# tracker.state-removed-also = none
# tracker.tag-feature = none
# tracker.tag-story = none
# tracker.tag-bug = none
# tracker.tag-spike = none
# tracker.tag-upkeep = none
# tracker.tag-risk = none
# tracker.tag-blocked = "blocked"
# tracker.tag-new = "fgraph"
# tracker.area = none
# tracker.iteration = none
# tracker.organization = none
# tracker.project = none
# tracker.token-file = none
# tracker.resolution-text = "ask"
# tracker.team = none
```

`none` is how a key that holds no value is listed: `parallel` without a
limit, `gate` without a command. It is no value of the file, so a gate named
`"none"`, listed in its quotes, is not mistaken for it.

`development.driver` names who drives the development: `developer`, the default,
or `agent`. It is held as written with the development off, and a record that
leaves it out works as before: no command asks for a complexity, an agent or a
goal. Set to `agent` with the development on, it asks a complexity of every work
item to start: `fgraph start S-0002` of one in Backlog that holds a Task and no
complexity exits 2 with `S-0002 has no complexity to start with: set it with
fgraph amend S-0002 --complexity low, medium or high`, and `fgraph status`
marks no such work item.

The seven keys of `[status]` say how many lines `fgraph status` and `fgraph watch`
list under each bucket and under the blocks Risks, Inbox and Outside in progress, the
first ones, `all` for every one; left out they are 5, `all`, 5, 5, 5, 5 and 5
(`backlog`, `in-progress`, `completed`, `removed`, `risks`, `inbox`, `outside`), the
frame of F-0017. A flag wins over a
key for that run: `--all` lists every line of every bucket and block and `--backlog`
the whole Backlog alone.
`fgraph status --format json` lists every item whatever they say.
`watch.buckets` names the buckets a frame of `fgraph watch` shows, `backlog`,
`in-progress`, `completed` and `removed`, in the order of the flow whatever the
order written; left out it names the four, and `fgraph status` lists every
bucket whatever it says. It names no Risk: the block of the open Risks is in every frame.
A running `fgraph watch` reads it anew at every frame, so a change of it shows in the next one.

`time.zone` names the zone every time `fgraph` prints in text is shown in, an
IANA name as `Europe/Sofia`; left out it is none, and every time is in UTC.
`fgraph config set time.zone Europe/Sofia` sets it, and a name that is no zone
exits 2 naming `time.zone`. Times stay stored in UTC.

#### fgraph config set

`fgraph config set` writes one key of the configuration into the file of the record. `fgraph config set KEY VALUE` writes that one key into the file and keeps the
others; a record without the file gains it:

```sh
fgraph config set development.enabled true
# set development.enabled = true

fgraph config set development.gate "make check"
# set development.gate = "make check"

fgraph config show
# git.commit = true
# development.enabled = true
# development.parallel = none
# development.merge = "merge-commit"
# development.gate = "make check"
# development.driver = "developer"
# development.mode = "branch"
# development.branch_max = none
# development.approver = "agent"
# development.test_paths = "tests/"
# development.shared_paths = "README.md, docs/"
# development.lint = none
# about.regions = "src"
# about.exclude = none
# delivery.push = false
# delivery.tag = "none"
# delivery.bump = none
# delivery.install = none
# delivery.install_at = "landing-and-release"
# delivery.main = "push"
# delivery.approver = "agent"
# limits.started = 3
# limits.agent = none
# archive.board = none
# status.backlog = 5
# status.in-progress = "all"
# status.completed = 5
# status.removed = 5
# status.risks = 5
# status.inbox = 5
# status.outside = 5
# watch.buckets = "backlog, in-progress, completed, removed"
# time.zone = none
# tracker.name = none
# tracker.approver = "agent"
# tracker.type-feature = none
# tracker.type-story = none
# tracker.type-bug = none
# tracker.type-spike = none
# tracker.type-upkeep = none
# tracker.type-risk = none
# tracker.state-backlog = none
# tracker.state-in-progress = none
# tracker.state-completed = none
# tracker.state-removed = none
# tracker.state-backlog-also = none
# tracker.state-in-progress-also = none
# tracker.state-completed-also = none
# tracker.state-removed-also = none
# tracker.tag-feature = none
# tracker.tag-story = none
# tracker.tag-bug = none
# tracker.tag-spike = none
# tracker.tag-upkeep = none
# tracker.tag-risk = none
# tracker.tag-blocked = "blocked"
# tracker.tag-new = "fgraph"
# tracker.area = none
# tracker.iteration = none
# tracker.organization = none
# tracker.project = none
# tracker.token-file = none
# tracker.resolution-text = "ask"
# tracker.team = none
```

The value `none` is refused for a key of free text, such as `tracker.area`:
none is how a key that is not set is shown, so `fgraph config set tracker.area none`
refuses with `tracker.area is "none": none is how a key that is not set is shown; fgraph config unset tracker.area clears it`
and exit 2, nothing written. `fgraph config unset tracker.area` clears the key. A key that holds
`none` as one of its own words, `delivery.tag`, is set as before.

VALUE is a text, read by what its key takes and never guessed from the text,
so `fgraph config set development.gate true` names the command `true`:

| Key                    | VALUE                                                      | Set as                                            |
| ---------------------- | ---------------------------------------------------------- | ------------------------------------------------- |
| `git.commit`           | `true` or `false`                                          | `fgraph config set git.commit false`              |
| `development.enabled`  | `true` or `false`                                          | `fgraph config set development.enabled true`      |
| `development.parallel` | a whole number of 1 or more                                | `fgraph config set development.parallel 2`        |
| `development.merge`    | `merge-commit`, `squash`, `fast-forward` or `pull-request` | `fgraph config set development.merge squash`      |
| `development.gate`     | a command line, one argument of the shell                  | `fgraph config set development.gate "make check"` |
| `development.driver`   | `developer` or `agent`                                     | `fgraph config set development.driver agent`      |
| `development.mode`     | `branch` or `trunk`                                        | `fgraph config set development.mode trunk`        |
| `development.branch_max` | a whole number of days as `1d`                           | `fgraph config set development.branch_max 1d`     |
| `development.approver` | `agent` or `developer`                                     | `fgraph config set development.approver developer` |
| `development.test_paths` | paths of the tests, separated by commas                  | `fgraph config set development.test_paths "tests/, spec/"` |
| `development.shared_paths` | paths two started work items may both name, separated by commas | `fgraph config set development.shared_paths "README.md, docs/"` |
| `development.lint`     | a command line, run by a completion with the files of the Task put in place of `{files}`, else appended | `fgraph config set development.lint 'make lint FILES="{files}"'` |
| `about.regions`        | folders of the repository root, separated by commas        | `fgraph config set about.regions "handbook, lib"` |
| `about.exclude`        | files and folders of the repository root, separated by commas | `fgraph config set about.exclude "src/shop/plumbing"` |
| `delivery.push`        | `true` or `false`                                          | `fgraph config set delivery.push true`            |
| `delivery.tag`         | `feature-close`, `close` or `none`                         | `fgraph config set delivery.tag close`            |
| `delivery.bump`        | a command line that holds `{version}`                      | `fgraph config set delivery.bump "make bump V={version}"` |
| `delivery.install`     | a command line                                             | `fgraph config set delivery.install "make install"` |
| `delivery.install_at`  | `landing-and-release` or `release`                         | `fgraph config set delivery.install_at release`   |
| `delivery.main`        | `push` or `pull-request`                                   | `fgraph config set delivery.main pull-request`    |
| `delivery.approver`    | `agent` or `developer`                                     | `fgraph config set delivery.approver developer`   |
| `limits.started`       | a whole number of 1 or more, or `all`                      | `fgraph config set limits.started 2`              |
| `limits.agent`         | a whole number of 1 or more                                | `fgraph config set limits.agent 1`                |
| `archive.board`        | the path of the `.board/` of board 1                       | `fgraph config set archive.board .board`          |
| `status.backlog`       | a whole number of 1 or more, or `all`                      | `fgraph config set status.backlog 3`              |
| `status.in-progress`   | a whole number of 1 or more, or `all`                      | `fgraph config set status.in-progress all`        |
| `status.completed`     | a whole number of 1 or more, or `all`                      | `fgraph config set status.completed 10`           |
| `status.removed`       | a whole number of 1 or more, or `all`                      | `fgraph config set status.removed 5`              |
| `status.risks`         | a whole number of 1 or more, or `all`                      | `fgraph config set status.risks 3`                |
| `status.inbox`         | a whole number of 1 or more, or `all`                      | `fgraph config set status.inbox 3`                |
| `status.outside`       | a whole number of 1 or more, or `all`                      | `fgraph config set status.outside 3`              |
| `watch.buckets`        | the buckets to show, separated by commas                   | `fgraph config set watch.buckets "backlog, in-progress"` |
| `time.zone`            | an IANA time zone name, as `Europe/Sofia`                  | `fgraph config set time.zone Europe/Sofia`        |
| `tracker.name`         | `azure-devops`                                             | `fgraph config set tracker.name azure-devops`     |
| `tracker.approver`     | `agent` or `developer`: who pushes to the tracker, `agent` unless set | `fgraph config set tracker.approver developer` |
| `tracker.type-feature` | a type of the tracker, as `Epic` | `fgraph config set tracker.type-feature Epic` |
| `tracker.type-story` | a type of the tracker, as `Epic` | `fgraph config set tracker.type-story Issue` |
| `tracker.type-bug` | a type of the tracker, as `Epic` | `fgraph config set tracker.type-bug Issue` |
| `tracker.type-spike` | a type of the tracker, as `Epic` | `fgraph config set tracker.type-spike Issue` |
| `tracker.type-upkeep` | a type of the tracker, as `Epic` | `fgraph config set tracker.type-upkeep Issue` |
| `tracker.type-risk` | a type of the tracker, as `Epic` | `fgraph config set tracker.type-risk Issue` |
| `tracker.state-backlog` | a state of the tracker, as `To Do` | `fgraph config set tracker.state-backlog "To Do"` |
| `tracker.state-in-progress` | a state of the tracker, as `To Do` | `fgraph config set tracker.state-in-progress "To Do"` |
| `tracker.state-completed` | a state of the tracker, as `To Do` | `fgraph config set tracker.state-completed "To Do"` |
| `tracker.state-removed` | a state of the tracker, as `To Do` | `fgraph config set tracker.state-removed "To Do"` |
| `tracker.state-backlog-also` | states of the tracker read as backlog beside `tracker.state-backlog`, separated by commas; a name that holds a comma cannot be listed | `fgraph config set tracker.state-backlog-also "New"` |
| `tracker.state-in-progress-also` | states of the tracker read as in progress beside `tracker.state-in-progress`, separated by commas; a name that holds a comma cannot be listed | `fgraph config set tracker.state-in-progress-also "Resolved, In Review"` |
| `tracker.state-completed-also` | states of the tracker read as completed beside `tracker.state-completed`, separated by commas; a name that holds a comma cannot be listed | `fgraph config set tracker.state-completed-also "Closed"` |
| `tracker.state-removed-also` | states of the tracker read as removed beside `tracker.state-removed`, separated by commas; a name that holds a comma cannot be listed | `fgraph config set tracker.state-removed-also "Cut"` |
| `tracker.tag-feature` | a tag of the tracker | `fgraph config set tracker.tag-feature feature` |
| `tracker.tag-story` | a tag of the tracker | `fgraph config set tracker.tag-story story` |
| `tracker.tag-bug` | a tag of the tracker | `fgraph config set tracker.tag-bug bug` |
| `tracker.tag-spike` | a tag of the tracker | `fgraph config set tracker.tag-spike spike` |
| `tracker.tag-upkeep` | a tag of the tracker | `fgraph config set tracker.tag-upkeep upkeep` |
| `tracker.tag-risk` | a tag of the tracker | `fgraph config set tracker.tag-risk risk` |
| `tracker.tag-blocked` | the tag of a blocked counterpart, `blocked` unless set | `fgraph config set tracker.tag-blocked stuck` |
| `tracker.tag-new` | the tag an item of the tracker carries to be listed as new, `fgraph` unless set | `fgraph config set tracker.tag-new mine` |
| `tracker.area` | an area path of the tracker | `fgraph config set tracker.area Proj` |
| `tracker.iteration` | an iteration path of the tracker | `fgraph config set tracker.iteration "Sprint 1"` |
| `tracker.organization` | an organization of Azure DevOps | `fgraph config set tracker.organization org` |
| `tracker.project` | a project of that organization | `fgraph config set tracker.project Proj` |
| `tracker.token-file` | a path of a file holding the token | `fgraph config set tracker.token-file ~/.azure-pat` |
| `tracker.resolution-text` | what fgraph tracker pull does with a title or a description edited in the tracker: `record` (put the counterpart back), `tracker` (take it into the item) or `ask` (list it), `ask` unless set | `fgraph config set tracker.resolution-text tracker` |
| `tracker.team` | the Azure DevOps team whose board shows the counterparts | `fgraph config set tracker.team my-team` |

The whole file is read back as a configuration before it replaces the one in
the record. A key the configuration does not have, a value the key does not
take and a combination it refuses -- the development on with the commits off
-- exit 2 naming the key, with nothing written:

```sh
fgraph config set development.enable true
# fgraph: error: development.enable is no key of the configuration

fgraph config set development.parallel 0
# fgraph: error: development.parallel is 0: it takes a whole number of 1 or more

fgraph config set development.enabled yes
# fgraph: error: development.enabled is "yes": it takes true or false

fgraph config set git.commit false
# fgraph: error: development.enabled is true while git.commit is false: the development needs the commits of the record
```

A set is a write of the record as any other. In a git repository fgraph
commits the file alone, under `fgraph: set development.enabled in the record`,
and a set commits the config file alone whenever the file
differs from the commit of main, also when the key already holds the value
given (a hand-edited file left uncommitted is committed by a set of the value
it holds), and makes no commit when the file equals the commit of main.
Whether a set is committed is read from the configuration it leaves:
one that turns the commits off, `fgraph config set git.commit false`, is left
uncommitted as every write after it, and one that turns them back on is
committed, so fgraph never commits a `config.toml` that turns its commits
off. On the branch of a Story the configuration is no file of its scope, and
a set exits 2 naming the Story the branch owns; `fgraph config show` runs
anywhere:

```sh
fgraph config set development.parallel 2
# fgraph: error: the configuration is not set here: the branch wi/S-0001-raise-the-stories-fgraph writes S-0001 alone
```

#### fgraph config unset

`fgraph config unset` takes a key of the configuration back to its default. `fgraph config unset KEY` takes a key back to its default: it removes the key
from the file, and a table left with no key with it. A key with no default,
`development.parallel` or `development.gate`, is then `none` again. It is
committed as a set is, under `fgraph: unset development.gate in the record`,
and a key the configuration does not have exits 2 naming it:

```sh
fgraph config unset development.gate
# unset development.gate = none
```

A key is taken back to its default by `fgraph config unset KEY`, which leaves
it out of the file, or by setting that default, `fgraph config set
development.merge merge-commit`, which writes it there. `parallel` and `gate`
have no default to set: an unset alone takes them back to none. A set or an
unset writes the file whole from its keys, so a comment written in it is not
kept. A `config.toml` fgraph refuses is refused by `fgraph config` too, as by
every command, and is mended in the file.

### fgraph seed

`fgraph seed` builds a throwaway record, with the state its options name, for a session that needs one. `fgraph seed DIR` builds a throwaway record for a session that needs one, in one command:
a git repository on `main` at DIR, made with `fgraph init`, and the state its options name.
DIR must not exist or be empty, and its parent must exist; otherwise it exits 2 and writes
nothing. Each step is a run of fgraph itself with DIR as its working directory, and it prints one
line per step, then the path of DIR. A step that fails ends the build with exit 2 naming it, and
DIR stays as far as it got. Nothing is written outside DIR, and no git config is set: git commits
under `GIT_AUTHOR_*` and `GIT_COMMITTER_*` of the environment when they are set, else under
`fgraph seed <seed@fgraph.invalid>`, set for that run alone.

- `--development on|off`: the value `development.enabled` has in the record at the end, `on` by
  default.
- `--landed N`: the Stories `S-0001` to `S-000N`, each with one Task, built in trunk mode: the
  Story and its Task added and started, the file `seed-k.txt` written and committed with
  `fgraph commit`, the Task and the Story completed at that commit, and the Story verified yes.
  At the end `development.mode` is back at its default and `development.enabled` is as
  `--development` names; none by default.
- `--finding ID=TEXT`, once per finding: an open finding on the landed Story ID, noted after the
  landings. The first `=` splits, so TEXT may hold one. An ID that is not one of the landed
  Stories exits 2 and writes nothing.

```sh
fgraph seed /path/to/throwaway --development off
# git init --initial-branch main
# fgraph init
# fgraph config set development.enabled false
# /path/to/throwaway
```

## Every command

### The record a command reads

`fgraph` looks for the record in this order: `--dir PATH`, taken without a
search; then the folder the key `fgraph.record` of the git configuration of the
clone names, a path relative to the root of the repository, read whatever
directory of the work tree `fgraph` runs in; then `.fgraph/`, then `fgraph/`,
in the directory it runs in. When none is there, it exits 2 and says to run
`fgraph init` or to pass the path. A `--dir` that names a directory that
holds no record, no `config.toml` and no `items/` in it, exits 2 naming it, and
nothing is read or written; `fgraph init` is the one command given a directory
that holds none. The developer sets the key and `fgraph` only
reads it: it lives in `.git/config`, which git does not track, so each clone
names its own.
With the development on, `fgraph start` of a work item or a Feature exits 2 and
writes nothing when the key holds an absolute path, since the worktree of a
started work item would read the record of main: name a path relative to the
root of the repository.
A key that names a folder that is no directory exits 2 and falls
back to nothing:

```sh
fgraph                      # uses ./.fgraph/, else ./fgraph/
fgraph --dir path/to/record # uses the directory given, without a search; it must hold the record itself, else it holds no record and is refused
git config fgraph.record .dpopchev  # said once per clone
fgraph status               # reads <root>/.dpopchev, from any directory of the clone
# fgraph: error: git config fgraph.record names /path/to/project/.dpopchev, which is no directory -- run fgraph init, or name another with git config fgraph.record PATH
```

### An id in any case

A command reads an id in any case, with its dash and its leading zeros left
out: `fgraph show f15`, `f-15`, `F15` and `f-0015` each show F-0015. What
`fgraph` prints is always the canonical form.

```sh
fgraph show f15             # shows F-0015, as fgraph show F-0015 does
```

### Help and version

`fgraph --help` prints the menu of the commands, and every command prints its
own help, its usage and its options, with `--help` or `-h`. Neither needs a
record:

```sh
fgraph start --help
# usage: fgraph start [-h] [--slug TEXT] [--agent NAME] [ID]
#
# fgraph start starts a work item, a Feature (through its first work item) or a
# Task, and with no id the first item of the Backlog that can start.
#
# positional arguments:
#   ID            the id of the work item, of the Task or of the Feature; left
#                 out, the first line of the Backlog that can start
#
# options:
#   -h, --help    show the help of this command and exit
#   --slug TEXT   the words of a work item's branch after its id, instead of its
#                 title's first four; of a Feature, those of its first work
#                 item; read with the development on
#   --agent NAME  the agent a work item is handed to, one word of at most 32
#                 letters, digits and . _ : / -; of a Feature, its first work
#                 item; read with the development on
```

`fgraph --version` prints the version of the installed fgraph on one line, and
exits 0; it needs no record either. It is the version of the wheel, the one
`pyproject.toml` holds, which `fgraph release` bumps only where `delivery.bump` is set (see fgraph release):

```sh
fgraph --version
# fgraph 0.21.0
```

### A record fgraph refuses

A record whose file was edited by hand or merged to name what is not there is
refused when it is read, by every command, with exit 2 and nothing written: a
parent, a dependency, a filed during, a superseded by, an amends or a term
that the record does not hold, an amends of a work item that is not completed, and a cycle
of dependencies or of one kind between terms, or of
knowledge lines that supersede one another. So is a file whose time holds no offset, a day alone as
`created = 2026-10-11`, and a file of `items/` whose id is not its name, as `S-0003.toml` copied by
hand from `S-0001.toml`. So is a started, blocked or completed file that holds no
Task, its `[[tasks]]` cut: every command refuses it, with exit 2 and nothing written.

```sh
fgraph status
# fgraph: error: /src/project/.fgraph/items/B-0001.toml: amends names S-0001, which is not completed
# fgraph: error: /src/project/.fgraph/items/S-0002.toml: depends on names S-0099, which is not in the record
# fgraph: error: /src/project/.fgraph/items/S-0001.toml: supersedes closes a cycle: S-0001#1 -> S-0001#2 -> S-0001#1
# fgraph: error: /src/project/.fgraph/items/S-0002.toml holds no Story: created = 2026-10-11 is a time with no offset: write it with one, as 2026-01-01 09:00:00+00:00
# fgraph: error: /src/project/.fgraph/items/S-0003.toml holds no Story: its id is S-0001, not S-0003
# fgraph: error: /src/project/.fgraph/items/S-0004.toml holds no Story: tasks is missing, which the state started takes
```

A file that holds a key or a state fgraph does not keep is refused in one line that
names the file and the key or the state, never the lines of the validator:

```sh
fgraph status
# fgraph: error: /src/project/.fgraph/items/S-0001.toml holds no Story: token is no key of the state backlog
# fgraph: error: /src/project/.fgraph/items/S-0001.toml holds no Story: started is missing, which the state blocked takes
```

A write whose file reads back different is refused the same way, the file as it was:

```sh
# fgraph: error: /src/project/.fgraph/items/S-0001.toml: the Story written reads back different
```

A title holding a byte that is no UTF-8 is refused the same way: one line naming
the file and the text, exit 2, and the item file is not written, nor any `.tmp`
file beside it:

```sh
# fgraph: error: /src/project/.fgraph/items/S-0003.toml: 'a t\udcfftle' cannot be written as UTF-8
```

A file name that is no UTF-8, as an old archive leaves it, is read as the disk spells it and
printed with each such byte as `\udcXX`, on stdout, on stderr and in `--format json` alike,
never in a traceback. `fgraph brief S-0001 --not-named` lists it, and `fgraph commit` and
`fgraph complete` refuse it as a file the brief does not name, since no text of a Task holds
such a name; a directory word of two segments or more, `src/sub/`, names the files under it.
`fgraph shortfall` prints the package of such a folder the same way. The list of the brief:

```sh
# src/caf\udce9.txt
```

### What a write of the record commits

When the record is inside a git work tree, `fgraph` commits every write of
it, unless `[git] commit = false` of its `config.toml` turns the commits off:
`add`, `amend`, `remove`, `reorder`, `start`, `block`, `unblock`, `complete`
and `config set` each leave one commit that holds the files of the record the
write changed, alone, under a message `fgraph` words. Whatever else is staged
or changed stays out of it:

```sh
fgraph add story "Raise the Stories fgraph lists under Backlog from 0 to 1" \
  --given "a record with no items" --when "a Story is added" \
  --then "fgraph status lists it under Backlog"
# added S-0001

git log -1 --format=%s --name-only
# fgraph: add S-0001 in the record
#
# .fgraph/items/S-0001.toml
```

A commit that changes only files of the record is typed `fgraph`, a fixed type with no key of the
configuration; commits already made keep `chore`. The other messages follow the write: `fgraph: add T-0001 of S-0001 in the
record`, `fgraph: amend S-0001 in the record` -- a Feature by its id, `fgraph:
amend F-0001 in the record` --, a Task with its work item, `fgraph: amend
T-0001 of S-0001 in the record`, `fgraph: reorder S-0002 before S-0001 in the
record` -- a Feature by its id, `fgraph: reorder F-0001 before S-0001 in the
record` --, `fgraph: start T-0001 of S-0001 in the record`,
`fgraph: start F-0001 in the record` for a Feature and its first work item
together, `fgraph: remove S-0001 in the record`, `fgraph: remove T-0001 of
S-0001 in the record` for a Task, `fgraph: remove F-0001 in the
record` for a Feature and its work items together, `fgraph: block S-0001 in
the record` and `fgraph: unblock S-0001 in the record` for a work item,
`fgraph: block T-0001 of S-0001 in the record`, `fgraph: unblock T-0001 of
S-0001 in the record`,
`fgraph: block F-0001 in the record` and `fgraph: unblock F-0001 in the
record` for a Feature, `fgraph: unblock F-0001 and start S-0002 in the
record` for a Feature and the next work item its unblock starts, `fgraph:
complete S-0001 in the record`, `fgraph: complete S-0001 and F-0001 in the
record` for a work item and the Feature it completes, `fgraph:
complete S-0001 and start S-0002 in the record` for a work item and the next
one of its Feature, which it starts, `fgraph: set development.enabled in the
record`. A write that leaves its file as it was
makes no commit. Outside a git work tree a write is made as before, with no
commit and no warning, and so is every write of a record with the commits
turned off. A commit git refuses exits 2 and names the git command, and every
file the write changed is put back as it was. A commit git refuses because it has
no identity exits 2 with the one line `fgraph: error: git has no identity to commit with: set user.name and user.email`, and the files are put back the same way.
The commits of the development and their messages stay yours.

Two `fgraph` run at one time on one record write one after the other: every
write takes the lock of its record before it reads and holds it through its
commit, so no two are given one id and no item is lost. The second waits up
to ten seconds, then says the line below, writes nothing and is run again.
`fgraph status` and the other views never wait:

```sh
fgraph add story "Raise the Stories fgraph lists under Backlog from 0 to 1" \
  --given "a record with no items" --when "a Story is added" \
  --then "fgraph status lists it under Backlog"
# fgraph: error: /src/project/.fgraph is being written by another fgraph: run the command again
```

A record git ignores is written without a commit. When a rule names the record
itself, in `.gitignore` or in `.git/info/exclude` (its name, with or without a
leading or a trailing slash), every write is made with no commit and no
warning. A rule that ignores the record without naming it, as `*` with
`!.gitignore`, makes every write, `fgraph init` included, say on the error
output, while `git.commit` is true, the line that follows (B-0043):

```text
fgraph: warning: nothing committed: /src/project/.fgraph is ignored by git by the rule * of .gitignore:1
```

With the development on, a start still makes the branch of the Story, at the
commit `main` is on:

```sh
echo ".fgraph/" >> .gitignore

fgraph add story "Raise the Stories fgraph lists under Backlog from 0 to 1" \
  --given "a record with no items" --when "a Story is added" \
  --then "fgraph status lists it under Backlog"
# added S-0001

fgraph start S-0001
# started S-0001
# branch wi/S-0001-raise-the-stories-fgraph in /src/project.worktrees/S-0001-raise-the-stories-fgraph
```

Git checks an ignored directory out in no worktree, so the record stays in
the checkout of `main` alone: the worktree holds the development, and the
Tasks of the Story are added, started and completed in the checkout of
`main`. `fgraph land S-0001 --message "..."` merges the branch there,
completes the Story at the merge commit with no commit of the record, and
removes the worktree and the branch. The start is held to `main` as any other.

A record of another name that is no part of the repository is named by the key
and ignored by a line in `.git/info/exclude`, written before `fgraph init`,
since a folder no rule names is committed by init and by every write as any
record. It then behaves as the record git ignores above, and a worktree reads
the folder under its own top, where an ignored one is not:

```sh
echo ".dpopchev/" >> .git/info/exclude
git config fgraph.record .dpopchev
fgraph init
# record: /path/to/project/.dpopchev
# fgraph delivery prints what each command of the record runs
```
