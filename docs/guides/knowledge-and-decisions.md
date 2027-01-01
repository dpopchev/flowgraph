# Knowledge and decisions

This guide is for a person who has never seen fgraph and has read nothing else. It takes some ten
minutes. Each command is typed in order, in one shell, and the lines under it are what it prints.
Where a command prints more than the guide shows, the guide keeps the lines that matter, in their
order. A test runs the commands as written.

## The problem

A reason for a choice lives in a chat or in someone's head. The choice goes into the code, and the
reason stays behind. A month later someone, or an AI agent (a program that works on code for a
person), reads the code, finds the choice odd and takes it out, because nothing beside the file says
why it is there.

A use case: a bakery takes cake orders on a small program. In a chat, the baker decides that the
order form refuses a same-day order, since the oven is full by noon. The rule goes into one file, and
the reason stays in the chat. A year later a developer who was never in that chat finds the refusal
odd. Nothing beside the file says why it is there, so they take it out. Same-day orders come through,
the oven is full, and a cake is promised for a day it cannot be baked. Had the reason been written
beside the file, the developer would have read it first.

fgraph keeps the reasons in a record, next to the code. The record is a folder of plain files that
git tracks, so git is its history. The words used below:

- a work item is one unit of work, with an id such as S-0001;
- a Story is a work item that adds a behavior a person can see;
- a Task is one step of a work item, here the change of one file;
- a knowledge line is one note kept on a work item: a finding, a decision or a deviation, told
  below;
- a decision governs a file when it is the rule for that file.

## When to use it

- A choice was made for a reason that a later reader would not know.
- A file is changed over months by more than one person, or by an AI agent.
- A reason was said in a chat and should outlive the chat.

## When not to use it

- For a choice that is undone the same day and needs no reason.
- As a diary of meetings. A line holds what was learned or decided, with its day, and no more.
- In place of a test. A decision says why a file is as it is; a check proves that it still is.

## Before the first command

You need git 2.28 or later, with a `user.name` and a `user.email`, since fgraph commits each write
of the record. You need fgraph on the path: the installation is in
[README.md](../../README.md#installation).

## The three kinds and the two marks

A knowledge line has one of three kinds:

- a finding is a fact learned while working, as "the oven takes twelve cakes a day";
- a decision is a choice with its reason and what was not taken, as "a same-day order is refused,
  since the oven is full by noon";
- a deviation is a departure from the agreed plan of the work, as "the Saturday orders, planned for
  this work item, are left for a later one".

A line has one of two marks, or none:

- standing: the line holds until a later line supersedes it, that is, replaces it while both
  stay in the record, as a decision that governs a file;
- open: the line is a question not settled yet, as "is the oven free on a Sunday".

A line with no mark is a plain note. Each line is noted on a work item, so it stays with the work it
came from, and no line is ever removed.

## The example: the cake orders of a bakery

The order form is one file, `src/bakery/cake.py`, which holds the lead time of an order. By the end,
the baker's rule is beside that file, a later rule replaces it, the file says what the new rule says,
and the first rule is still in the record.

### Step 1: make the record and the file

A record lives in a git repository, so git comes first. The file holds the lead time of the form,
two days, and git commits it.

```sh
git init -q -b main
fgraph init
# record: <path>/.fgraph
# gitignore: added /local/ to <path>/.gitignore
# fgraph delivery prints what each command of the record runs
mkdir -p src/bakery
printf 'LEAD_DAYS = 2\n' > src/bakery/cake.py
git add src
git commit -q -m "add the cake order"
```

### Step 2: make the work item

A Story states one criterion, with a Given (where you start), a When (what happens) and a Then (what
you see). The first work item gets the id S-0001.

A term is a word of the project with its meaning. The Story is tagged with it, so the word shows the
work about it.

```sh
fgraph add term cake --means "a cake a customer orders ahead"
# added cake
fgraph add story "A customer orders a cake two days ahead" --given "a customer at the counter" --when "the baker takes the order" --then "the order is kept for its day" --about cake
# added S-0001
```

### Step 3: note what is learned while working

The baker finds that the oven takes twelve cakes a day. That is a finding, noted on the work item.
A question still open is a finding noted with the open mark.

```sh
fgraph note S-0001 --finding "the oven takes twelve cakes a day"
# noted S-0001
fgraph note S-0001 --finding "is the oven free on a Sunday" --mark open
# noted S-0001
```

### Step 4: note the decision and the file it governs

The baker decides the rule. The decision is noted with the file it governs, given by `--governs`, and
with the standing mark, since it holds until a later line supersedes it. Its text gives the reason
and what was not taken.

```sh
fgraph note S-0001 --decision "a cake is ordered two days ahead and a same-day order is refused, since the oven is full by noon" --governs src/bakery/cake.py --mark standing
# noted S-0001
fgraph show S-0001
# Knowledge (3)
#   finding  <date> UTC  S-0001#1  the oven takes twelve cakes a day
#   finding  <date> UTC  S-0001#2  is the oven free on a Sunday  (open)
#   decision  <date> UTC  S-0001#3  a cake is ordered two days ahead and a same-day order is refused, since the oven is full by noon  (standing)  (governs src/bakery/cake.py)
```

### Step 5: ask the file

`fgraph about` of a file asks what governs it. The answer is the decision, with its mark. A developer
of a later year reads it before the code.

```sh
fgraph about src/bakery/cake.py
# Governed by
#   decision  <date> UTC  S-0001#3  a cake is ordered two days ahead and a same-day order is refused, since the oven is full by noon  (standing)
```

### Step 6: a second work item changes the file

A second Story changes the file, and its Task names the file. A brief is what a person or an AI agent
is handed to work a work item. The brief shows the decision that governs the file before any edit is
made.

```sh
fgraph add story "A customer orders a cake for the next day" --given "a customer at the counter" --when "the baker takes the order" --then "the order is kept for the next day" --about cake
# added S-0002
fgraph add task "Change src/bakery/cake.py to take the order a day ahead" --parent S-0002 --output "changed: src/bakery/cake.py"
# added T-0001 to S-0002
fgraph brief S-0002
# S-0002  A customer orders a cake for the next day
# Governed by
#   decision  <date> UTC  S-0001#3  a cake is ordered two days ahead and a same-day order is refused, since the oven is full by noon  (standing)
```

### Step 7: note a deviation, then replace the decision

The plan of the second work item had the Saturday orders in it. The baker leaves them for a later
work item, which departs from the plan, so it is noted as a deviation, with no mark. The rule itself
changes: the oven is free after noon the day before, so one day ahead is enough. The new decision
names the first one with `--supersedes`, so the record keeps both: a line is live while no later
line supersedes it, and the first is live no more.

```sh
fgraph note S-0002 --deviation "the Saturday orders, planned for this work item, are left for a later one"
# noted S-0002
fgraph note S-0002 --decision "a cake is ordered one day ahead, since the oven is free after noon the day before" --supersedes S-0001#3 --governs src/bakery/cake.py --mark standing
# noted S-0002
```

### Step 8: change the file to say what the new decision says

The file still says two days, and the live decision says one. The Task changes the file, and git
commits it, so the code and the decision agree.

```sh
printf 'LEAD_DAYS = 1\n' > src/bakery/cake.py
git add src
git commit -q -m "take a cake order one day ahead"
```

### Step 9: read what is live, and what was replaced

`fgraph knowledge --live` lists the lines that no later line supersedes, the newest first. The first
decision is not among them. `fgraph show` of that line ends with the line that replaced it. The file
asked again answers with the later decision.

```sh
fgraph knowledge --live
# <date> UTC  decision  S-0002#2  a cake is ordered one day ahead, since the oven is free after noon the day before  (standing)  (governs src/bakery/cake.py)
# <date> UTC  deviation  S-0002#1  the Saturday orders, planned for this work item, are left for a later one
# <date> UTC  finding  S-0001#2  is the oven free on a Sunday  (open)
# <date> UTC  finding  S-0001#1  the oven takes twelve cakes a day
fgraph show S-0001#3
# <date> UTC  decision  S-0001#3  a cake is ordered two days ahead and a same-day order is refused, since the oven is full by noon  (standing)  (governs src/bakery/cake.py)  (superseded by S-0002#2)
fgraph about src/bakery/cake.py
# Governed by
#   decision  <date> UTC  S-0002#2  a cake is ordered one day ahead, since the oven is free after noon the day before  (standing)
```

## What you have now

- A rule with its reason and what was not taken, beside the file it governs.
- The file asked, and the brief of the next work item, answering with the rule before any edit.
- A later rule that replaces the first, with the file changed to say the same, and the first kept in
  the record.

## Read next

- [fgraph note](../reference.md#fgraph-note): the three kinds, the marks, `--governs` and
  `--supersedes`.
- [fgraph about](../reference.md#fgraph-about): what governs a file, and a line through its terms.
- [fgraph brief](../reference.md#fgraph-brief): the whole brief that an agent is handed.
- [fgraph show](../reference.md#fgraph-show): one item or one line, with what supersedes it.
- [fgraph knowledge](../reference.md#fgraph-knowledge): the lines of the record, with `--search` to
  find a word and `--kind` to list one kind.
- [Agents](../agents.md): give the record to an AI agent as tools.
- [README.md](../../README.md#features): the other pillars, each with a link.
