# Vocabulary and business model

This guide is for a person who has never seen fgraph. It takes some ten minutes. Each command is
typed in order, in one shell, and the lines under it are what it prints. Where a command prints more
than the guide shows, the guide keeps the lines that matter, in their order. A test runs them as
written.

## The problem

Every project has words: order, customer, refund. Two people use one word for two things, and
nobody sees it until the code is wrong. An AI agent that reads the code does worse: it guesses what
the word means.

The steps of a business have the same trouble. How an order goes from a customer to a drink in
their hand lives in heads, on a slide, or in a wiki that nobody updates.

A use case: the owner of a coffee bar asks a developer for an app to take orders. The owner says
"order" for everything from a customer asking for a drink to the drink in their hand. The developer
reads it as the ticket the barista works from, which ends when the drink is made. So the app has
no screen for the last step, the drink going to the customer, and nobody was ever said to do it.
Drinks wait on the counter and the app calls them done. Had both written down the word, its meaning
and the steps of the bar first, the gap would have shown on the first day. The example below does
that, and a step with no one to do it shows in step 6.

fgraph keeps that writing in a record, next to the code. The record is a folder of plain files that
git tracks, so git is its history. The record holds:

- a term: a word of the project, with its meaning;
- a workflow: the steps of a business in order, and who does each one;
- a link between two terms, as "a step is part of a workflow";
- a category, which says what role a term plays.

## When to use it

- A word of the project is read two ways by two people.
- An AI agent works on the code and needs the words of the business.
- A business is written down before its code, or beside it.
- Work should be tied to the words it is about.

## When not to use it

- For a small script, where a name says it all.
- To run a business. fgraph does not move an order or choose which way a loop goes. It writes the
  steps down and reads them back in order.
- To draw a picture to a layout. The diagram is text made from the record, and the viewer lays it
  out.
- Where someone on the team has an fgraph older than 0.66.0. Read the warning below first.

## Before the first command

You need git 2.28 or later, with a `user.name` and a `user.email`, since fgraph commits each write
of the record.
You need fgraph on the path: the installation is in [README.md](../../README.md#installation).

An fgraph older than 0.66.0 refuses the whole record once it holds a category or a relation (a link
between two terms) you declared. Each of its commands stops with a line that names the file and the
key it does not know. So bring every machine of the team, and each `fgraph mcp` and `fgraph watch`
that runs, to 0.66.0 or later before the first category is written.

## The example: a coffee bar

The bar has one workflow: a customer asks for a drink, the barista makes it and tastes it, and
hands it over. A drink that tastes wrong is made again. By the end, fgraph reads that back to you.

### Step 1: make the record

Nothing is written before there is a record. A record lives in a git repository, so git comes
first, and the command below names its first branch `main`. Then look at the number
`fgraph --version` prints. It must be 0.66.0 or later: if it is lower, the warning above applies
to you, so upgrade fgraph before you go on.

```sh
git init -q -b main
fgraph init
# record: <path>/.fgraph
# gitignore: added /local/ to <path>/.gitignore
# fgraph delivery prints what each command of the record runs
fgraph --version
# fgraph <version>
```

### Step 2: name the words

A workflow starts as words. A term is one word with its meaning in one sentence. The bar needs
nine: the workflow, its four steps, the two people and two words that join the steps. Right now
they are plain terms. Nothing says yet which is a step and which is a person.

```sh
fgraph add term coffee-order --means "everything from a customer asking for a drink to the drink in their hand"
# added coffee-order
fgraph add term order-drink --means "the customer asks for a drink"
# added order-drink
fgraph add term make-drink --means "the barista makes the drink"
# added make-drink
fgraph add term check-drink --means "the barista tastes the drink before it leaves the bar"
# added check-drink
fgraph add term hand-over --means "the drink goes to the customer"
# added hand-over
fgraph add term customer --means "the one who buys a drink"
# added customer
fgraph add term barista --means "the one who works the bar"
# added barista
fgraph add term followed-by --means "the step done next"
# added followed-by
fgraph add term done-by --means "who does the step"
# added done-by
fgraph terms
# project (9)
#   barista  the one who works the bar
```

### Step 3: say what role each word plays

A category tells fgraph, and the next reader, the role of a term. There are four:

- a workflow is the steps of a business, from its start to its end;
- an activity is one step of a workflow;
- an actor is who does a step;
- a relation is a word that joins two terms, as "followed by".

A term has one category or none. Give each of the nine its own.

```sh
fgraph amend coffee-order --category workflow
# gave coffee-order the category workflow
fgraph amend order-drink --category activity
# gave order-drink the category activity
fgraph amend make-drink --category activity
# gave make-drink the category activity
fgraph amend check-drink --category activity
# gave check-drink the category activity
fgraph amend hand-over --category activity
# gave hand-over the category activity
fgraph amend customer --category actor
# gave customer the category actor
fgraph amend barista --category actor
# gave barista the category actor
fgraph amend followed-by --category relation
# gave followed-by the category relation
fgraph amend done-by --category relation
# gave done-by the category relation
```

The category now sorts the list. This one lists the actors alone:

```sh
fgraph terms --category actor
# project (2)
#   barista  the one who works the bar  (actor)
#   customer  the one who buys a drink  (actor)
```

### Step 4: put the steps in the workflow

Which steps belong to which workflow? `part-of` says it: a step is part of its workflow. It is one
of the two relations fgraph keeps itself. The other is `is-a`, as a latte is a drink.

```sh
fgraph relate order-drink part-of coffee-order
# related order-drink part-of coffee-order
fgraph relate make-drink part-of coffee-order
# related make-drink part-of coffee-order
fgraph relate check-drink part-of coffee-order
# related check-drink part-of coffee-order
fgraph relate hand-over part-of coffee-order
# related hand-over part-of coffee-order
```

### Step 5: put the steps in order and say who does them

The order of the steps and the actor of each are your own relations, declared in step 3 as terms of
the category relation. Only two names are read: `followed-by` gives the order and `done-by` gives
the actor. A relation of any other name is kept, and read as neither.

The loop is the point of this step. After `check-drink` the drink goes to `hand-over`, or back to
`make-drink` when it tastes wrong, and fgraph keeps both. Nobody is told yet who hands the drink
over.

```sh
fgraph relate order-drink followed-by make-drink
# related order-drink followed-by make-drink
fgraph relate make-drink followed-by check-drink
# related make-drink followed-by check-drink
fgraph relate check-drink followed-by hand-over
# related check-drink followed-by hand-over
fgraph relate check-drink followed-by make-drink
# related check-drink followed-by make-drink
fgraph relate order-drink done-by customer
# related order-drink done-by customer
fgraph relate make-drink done-by barista
# related make-drink done-by barista
fgraph relate check-drink done-by barista
# related check-drink done-by barista
```

### Step 6: read the workflow

`fgraph about` of a term lists what the record knows of it. Of a workflow it lists the activities
in order. Each line has its place, the step, who does it (`by`), the step that comes next (`then`)
and a step it goes back to (`back to`). The step with no one to do it reads `by no actor`: the
record has shown a gap that no one had seen.

```sh
fgraph about coffee-order
# coffee-order
#   means  everything from a customer asking for a drink to the drink in their hand
#   category  workflow
#   parts  check-drink, hand-over, make-drink, order-drink
#   added  <date> UTC
#   activities (4)
#     1  order-drink  by customer  then make-drink
#     2  make-drink  by barista  then check-drink
#     3  check-drink  by barista  then hand-over  back to make-drink
#     4  hand-over  by no actor
```

A term the code implements in several packages is read the same way, from the files git tracks:
`fgraph about order --domains` lists each domain of the regions that hold a home of the term, the
file or folder named after it, and the class named after it with its fields. The regions are the
folder `src` until `fgraph config set about.regions "lib, tools"` names the folders of the
repository root to read instead, as in a repository whose code sits in a folder `lib` and a folder
`tools`; a number prefix of a folder, as in `10_order`, is dropped to match the term, and a folder no
file of which git holds is refused. A module that implements no term, as a folder of helpers, is left
out of the listing, and of the packages `fgraph shortfall` lists with no term, by
`fgraph config set about.exclude "lib/shop/plumbing"`. With the regions set, a `lib/shop/order.py` that defines `class Order`
with the fields `id: str` and `total: int`, and a `tools/billing/invoice.py` whose `billed` takes an
`Order` and returns an `Invoice`, list the term `order` as:

```text
order
  means  what a customer asks for
  domains (1)
    lib/shop/order.py
      home  lib/shop/order.py
        Order
          id: str
          total: int
      no other state
      related by  tools/billing/invoice.py
        billed  Order -> Invoice
```

A folder of text files named after the term, as `10_order` in a folder `handbook`, is a domain of
it too, with the headings of its `.tex` files, a chapter, a section or a subsection, and then their
labels, each in the order they stand and the first 10 of each. It relates to another folder by a
reference to its labels, `\ref` or `\cref`, or by an input of one of its files, `\input`. With
`fgraph config set about.regions "handbook, lib"`, a `10_order` that holds a section `Order`
labelled `sec:order`, a `20_invoice` that refers to `sec:order`, and the module `lib/shop/order.py`,
the term `order` is listed as:

```text
order
  means  what a customer asks for
  domains (2)
    handbook/10_order
      home  handbook/10_order/
        headings
          Order
        labels
          sec:order
      related by  handbook/20_invoice
        sec:order
    lib/shop/order.py
      home  lib/shop/order.py
        Order
          id: str
          total: int
      no other state
      relates to no other term
```

and `fgraph about invoice --domains` lists under `handbook/20_invoice` a line `relates` with
`order  1 label referred`, so the folder that leans on another is found from either side. A folder
of text files lists no states, and a folder inside it is no second domain.

Where neither `src` nor a region holds a file the answer is one line, `no region: no file in src/
(about.regions lists the regions)`. Two domains that
hold an `Order` stay two blocks, so the difference between them is read at a glance. A domain whose
home holds no class named after the term lists by name the classes it defines, and a name that
more than half the packages hold as a file, as `model` or `types`, is read as a role of a
package and left out with one line that says so.

Under the block of a domain, the states of the term are listed: a move, a function of the domain
that takes an `Order` and returns a `PackedOrder` of one base with it, or joined with it in a
union, is a line `packed  Order -> PackedOrder` under `states`, and one that returns the `Order`
it takes, as a rename, is under `updates`. A move changes nothing, it returns the next state; the
command that runs it does the change, and a line `run by` under the move names it with its domain,
as `pack_order  src/shipping`, whether it calls the move itself or
through a private function or another move; a function that returns a state is none. A constructor and a private function are listed in neither, and a
domain with none says `no other state`.

The second kind of action relates two terms: a function of the domain that names an `Order` and an
`Invoice` in its signature is listed under a line `relates` with the count of the names the domain
imports of the other term, and the `Order` lists the domain of the `Invoice` as one that relates to
it. A term whose functions name no type of another term says `relates to no other term`.

A relation held in data counts too: an `Order` with the field `invoice: InvoiceId`, where the
package of the invoice holds `InvoiceId`, is listed under `relates` as `Order.invoice: InvoiceId`
below the line `invoice  1 name imported`, and `fgraph about invoice --domains` lists the domain of
the order as `related by  src/order` with the same line. A field typed `str` is no relation, as an
id with no type shows none.

Two lines follow the blocks when the code holds a naming case. When the `Order` of billing has other
fields than the `Order` of shipping, one line says `Order has 2 shapes`, and when the fields of the
`Order` of shipping are those of a `Parcel` of returns, one line says so. Both stay the names they
are: two terms may share one definition, and one term may hold a different one in each domain.

Two domains may also hold one definition under two names that no term names. `fgraph about
--domains`, with no term, starts from the code: it lists each set of field names that two domains
hold in classes of different names, as a `Receipt` of billing and a `Slip` of shipping that both
have `id` and `total`, each class with its domain and its file, and the term beside it when it is
a type of one. It only tells where one definition lives twice; it merges and renames nothing.

### Step 7: close the gap

The barista hands the drink over. Say so, and read the workflow again.

```sh
fgraph relate hand-over done-by barista
# related hand-over done-by barista
fgraph about coffee-order
# coffee-order
#   activities (4)
#     4  hand-over  by barista
```

### Step 8: tie the business to a work item

The bar is written down and no code exists yet. A work item is one unit of work. A Story is the
kind that adds a behavior, and it states one criterion: a Given (where you start), a When (what
happens) and a Then (what you see). `--about` tags the Story with a term. From then on the term
lists the Story, and whoever is handed the Story is handed the term and its meaning.

```sh
fgraph add story "Raise the drinks the bar checks before they leave from none to every one" \
  --given "a drink is made" --when "the barista checks it" --then "a drink that is wrong is made again" \
  --about coffee-order
# added S-0001
fgraph brief S-0001
# S-0001  Raise the drinks the bar checks before they leave from none to every one
#   about        coffee-order
# Terms (1)
#   coffee-order  everything from a customer asking for a drink to the drink in their hand
```

The Story is the first item of this record, so its id is S-0001. `fgraph brief` prints what a person
or an agent is handed to work it. Its lines show the term the Story is about, and under Terms what
that term means.

The term lists the Story as well, beside the workflow you read before:

```sh
fgraph about coffee-order
# coffee-order
#   activities (4)
#     4  hand-over  by barista
#   items  S-0001
```

### Step 9: see it as a diagram

A review reads a picture faster than a list. This command prints the workflow as Mermaid text.
GitHub and many editors draw a block of it. A step back is an edge like any other.

```sh
fgraph terms coffee-order --format mermaid
# flowchart TD
#   t_barista["barista"]:::actor
#   t_check_drink["check-drink"]:::activity
#   t_coffee_order["coffee-order"]:::workflow
#   t_customer["customer"]:::actor
#   t_hand_over["hand-over"]:::activity
#   t_make_drink["make-drink"]:::activity
#   t_order_drink["order-drink"]:::activity
#   t_check_drink -->|part-of| t_coffee_order
#   t_hand_over -->|part-of| t_coffee_order
#   t_make_drink -->|part-of| t_coffee_order
#   t_order_drink -->|part-of| t_coffee_order
#   t_check_drink -->|done-by| t_barista
#   t_check_drink -->|followed-by| t_hand_over
#   t_check_drink -->|followed-by| t_make_drink
#   t_hand_over -->|done-by| t_barista
#   t_make_drink -->|done-by| t_barista
#   t_make_drink -->|followed-by| t_check_drink
#   t_order_drink -->|done-by| t_customer
#   t_order_drink -->|followed-by| t_make_drink
```

### Step 10: read the graph of the project

A tool or an agent reads the whole record as one JSON document, the graph: its nodes and the edges
between them. Each term is of the project side, the words of what you build, or of the process side,
the words of how the work is done with fgraph, as `gate` and `landing`. A term named as a process
word, `gate` among them, is put on the process side, and `fgraph add term` warns you of it. You may
also move a term to the process side by hand. `--side project` keeps the terms of the project and
each edge that touches one. The far end of such an edge is kept too, so your Story shows as
`"outside": true`: it is no term.

The document is long, so these two commands print its first and last lines:

```sh
fgraph graph --side project | head -9
# {
#   "nodes": [
#     {
#       "id": "S-0001",
#       "kind": "story",
#       "title": "Raise the drinks the bar checks before they leave from none to every one",
#       "bucket": "backlog",
#       "outside": true
#     },
fgraph graph --side project | tail -9
#     {
#       "kind": "about",
#       "from": "S-0001",
#       "to": "coffee-order"
#     }
#   ],
#   "knowledge": [],
#   "side": "project"
# }
```

## What you have now

- Nine words with a meaning each, and a role for each.
- A workflow in order, with its loop and the one who does each step.
- A work item tied to the workflow, before any code.
- The same record as a list, a diagram and a graph.

## Read next

- The commands used here, each under a heading of its own in the reference with every option:
  [fgraph add term](../reference.md#fgraph-add-term),
  [fgraph amend term](../reference.md#fgraph-amend-term),
  [fgraph relate](../reference.md#fgraph-relate), [fgraph terms](../reference.md#fgraph-terms),
  [fgraph about](../reference.md#fgraph-about) and [fgraph graph](../reference.md#fgraph-graph).
  The refusals of a declared relation are under fgraph relate, how a loop is read under fgraph
  about, and `--side` under fgraph amend term.
- [Quickstart](../quickstart.md): from a work item to its landing and its verified answer.
- [Agents](../agents.md): give the record to an AI agent as tools.
- [The features of fgraph](../../README.md#features): the other five pillars, each with a link.
