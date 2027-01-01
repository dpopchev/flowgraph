# In sync with the code

This guide is for a person who has never seen fgraph. It takes some ten minutes. Each command is
typed in order, in one shell, and the lines under it are what it prints. Where a command prints more
than the guide shows, the guide keeps the lines that matter, in their order. Where a command exits
with a status other than 0, the last line under it says so, as `# (exit 1)`. A test runs them as
written.

## The problem

A team agrees on the words of its project: invoice, shipping, refund. Each word has a meaning, and
the code has a place for it. Then the code moves on, or the words do, and the two drift apart.
Nobody sees it until a person reads both.

An AI agent that reads a word with no code behind it, or code with no word behind it, guesses what
it means. Then it writes the wrong code.

A use case: a shop keeps the word invoice, "a bill sent to a customer", in its notes. A year on, a
developer asks an agent to add refunds. The agent finds the word and no code for it, so it writes an
invoice of its own, with fields (the named values an invoice holds) it chose. The shop had one
already, under another name, and now has two that disagree. The reverse is as bad: a package that no
word names has no meaning for the next reader, who guesses again. Had the shop listed the words that
the code lacks, and the packages that no word names, the day it changed, neither would have gone on.

fgraph keeps the words in a record, next to the code. The record is a folder of plain files that git
tracks, so git is its history. The record holds terms. A term is a word of the project, with its
meaning. The code is read from the folder `src/`. A module is one file there, as `invoice.py`. A
package is a folder inside a folder of `src/`, as `src/shop/billing`. fgraph lists each term that no
module or package is named after, and each package that no term names. Each is a gap.

## When to use it

- The words of the project and its code live in one repository.
- An AI agent writes code from the words and must find the code behind each one.
- A new package should not land with no word to say what it is.
- A team wants to see, at each change, the gap the change makes.

## When not to use it

- Where the words are not kept as terms. fgraph has nothing to set the code against.
- To check that a meaning is still right. fgraph compares the names of modules and packages with the
  names of terms. It does not read whether the meaning of a term still fits the code under it.
- Where the code is not Python and you want its types. fgraph reads the types and fields of Python
  files alone. A file of another language gives its name, and no more.
- For code outside `src/`. fgraph reads the names under `src/` alone.

## Before the first command

You need git 2.28 or later, with a `user.name` and a `user.email`, since fgraph commits each write
of the record.
You need fgraph on the path: the installation is in [README.md](../../README.md#installation).

## The example: a small shop

The shop has some code for billing. Its team agreed two words, billing and invoice. By the end, the
record and the code say the same, and a new gap cannot get into `main`.

### Step 1: make the record and the first code

A record lives in a git repository, so git comes first. A branch is a line of commits that git
keeps, and `main` is the one the team shares. The first module is a file under `src/shop/billing`,
the package of the shop that bills.

```sh
git init -q -b main
fgraph init
# record: <path>/.fgraph
# gitignore: added /local/ to <path>/.gitignore
# fgraph delivery prints what each command of the record runs
mkdir -p src/shop/billing
printf 'CURRENCY = "EUR"\n' > src/shop/billing/currency.py
```

### Step 2: name the words

The team writes its two words as terms.

```sh
fgraph add term billing --means "everything about charging a customer"
# added billing
fgraph add term invoice --means "a bill sent to a customer"
# added invoice
```

### Step 3: list what the code lacks

`fgraph shortfall` prints one heading for each kind of gap. Two of them compare the record with the
code: `term-no-module` lists a term that no module or package is named after, and `package-no-term`
lists a package that no term names. The word billing is named by the folder `billing`, so it is no
gap. The word invoice has no file or folder named after it, so it is one.

```sh
fgraph shortfall
# term-no-module (1)
#   invoice  a bill sent to a customer
# package-no-term (0)
```

### Step 4: add the module

The code the word lacks is a module named `invoice.py`, with a dataclass (a Python class that holds
named fields) of three fields.

```sh
printf 'from dataclasses import dataclass\n\n\n@dataclass\nclass Invoice:\n    number: int\n    total: int\n    paid: bool\n' > src/shop/billing/invoice.py
fgraph shortfall
# term-no-module (0)
# package-no-term (0)
```

### Step 5: read the term back with its types

`fgraph about` of a term lists what the record knows of it. Once a module is named after the term,
it prints the model of the term: the types of that module and their fields. fgraph reads them from
the code each time and keeps nothing.

```sh
fgraph about invoice
# invoice
#   means  a bill sent to a customer
#   model (1)
#     Invoice  src/shop/billing/invoice.py
#       number: int
#       total: int
#       paid: bool
```

### Step 6: start a branch

New work goes on a branch of its own, so that `main` is not touched until the work is ready.
fgraph has committed the record by itself. The code is yours to commit, and the branch starts from
there.

```sh
git add src
git commit -q -m "add the billing code"
git switch -q -c shipping
```

### Step 7: add code that no word names

On the branch the team adds a package for shipping, with no term for it yet.
`fgraph shortfall --since main` lists the gaps that exist now and did not exist on `main`: the gaps
of the branch, and no other. It exits 1 when it finds one, so a script can stop on it.

```sh
mkdir -p src/shop/shipping
printf 'FEE = 5\n' > src/shop/shipping/parcel.py
fgraph shortfall --since main
# term-no-module (0)
# package-no-term (1)
#   shipping
# (exit 1)
```

### Step 8: close the gap with a term

The gap is closed by giving the package its word. The command that listed it now has nothing to say,
and neither has the plain list.

```sh
fgraph add term shipping --means "getting a parcel to a customer"
# added shipping
fgraph shortfall --since main
# no new gap since main
fgraph shortfall
# term-no-module (0)
# package-no-term (0)
```

A package that implements no term, as a folder of helpers, needs no word. `fgraph config set
about.exclude src/shop/helpers` leaves it, and what is under it, out of `fgraph shortfall` and out
of `fgraph about invoice --domains`; the developer sets it, since the tools of an agent session
refuse the key.

### Step 9: keep a new gap out of main

A landing is the merge of a branch into `main`. `fgraph land` does it for a work item (one unit of
work that the record keeps), and the quickstart shows one. With the development turned on (the
setting development.enabled, set in step 9), fgraph runs the gate, a command of the record, after the
merge and before it commits the landing. A gate that exits with a status other than 0 stops the
landing and leaves `main` as it was. During the gate `main` still names the commit before the merge,
so `fgraph shortfall --since main` lists the gaps that landing would add. Make the gate that command.

```sh
git add src
git commit -q -m "add the shipping code"
git switch -q main
git merge -q shipping
fgraph config set development.enabled true
# set development.enabled = true
fgraph config set development.gate "fgraph shortfall --since main"
# set development.gate = "fgraph shortfall --since main"
```

From now on a landing that adds a package no term names, or a term no module or package is named
after, is refused, and the gap is closed before it gets in.

## What fgraph compares

fgraph compares names. It lists a term when no module and no package has its name. It lists a
package when no term has its name. It does not list a single module that no term names: a file such
as `currency.py` in step 1 is in sync with no word of its own, and that is no gap. A term and a name
match when they read the same once case and one trailing `s` are set aside, and a hyphen reads as an
underscore. So `invoice` matches `invoice.py` and `invoices.py`. That is all it reads.

It does not read whether the meaning still fits the code. A term `invoice` with a module
`invoice.py` that now holds a refund is in sync to fgraph. Keeping a meaning right stays with the
people who read it.

## What you have now

- A term for each package of the code, and a module or package for each term.
- The types of a term, read from its module by `fgraph about`.
- The gaps of a branch, named alone by `fgraph shortfall --since main`.
- That command in the gate of a landing, so that a new gap does not get in.

## Read next

- [fgraph shortfall](../reference.md#fgraph-shortfall): the kinds of gap, the match of names and
  `--since`.
- [fgraph about](../reference.md#fgraph-about): the model of a term and its types.
- [fgraph config](../reference.md#fgraph-config): the key of the gate.
- [Quickstart](../quickstart.md): from a work item to its landing and its verified answer.
- [The features of fgraph](../../README.md#features): the other five pillars, each with a link.
