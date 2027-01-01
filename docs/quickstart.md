# Quickstart

This page takes an empty directory to a term, a knowledge line that governs a file and a work item
landed with its closing answered yes. It is 19 commands, run in order in one shell. It needs git and
fgraph on the path (`make install` in a checkout of flowgraph, README.md), and git given a
user.name and a user.email, since fgraph commits each write of the record. A test runs them, and the
lines under a command are what it prints.

## Make the record

Git makes the repository, fgraph makes the record in it and the development is turned on, so a
work item lands by a merge.

```sh
git init -q -b main
fgraph init
# record: <path>/.fgraph
# gitignore: added /local/ to <path>/.gitignore
# fgraph delivery prints what each command of the record runs
fgraph config set development.enabled true
# set development.enabled = true
```

## Name the domain

A term is a word of the domain with its meaning. A Story states one criterion, and its title names
the outcome. A Task carries the check that proves its output.

```sh
fgraph add term greeting --means "the one line hello.sh prints"
# added greeting
fgraph add story "Raise the greetings hello.sh prints from none to one" \
  --given "a checkout" --when "sh hello.sh runs" --then "it prints hello" --about greeting
# added S-0001
fgraph add task "Add hello.sh, which prints hello" --parent S-0001 \
  --output "created: hello.sh" --check "sh hello.sh"
# added T-0001 to S-0001
```

## Work it

The start makes the branch wi/S-0001-hello in a worktree beside the checkout, and the work is done
there. The check of a Task must fail before its work: fgraph complete runs it at the first parent.

```sh
fgraph start S-0001 --slug hello
# started S-0001
# branch wi/S-0001-hello in <path>
cd "../$(basename "$PWD").worktrees/S-0001-hello"
fgraph start T-0001
# started T-0001 of S-0001
printf 'echo hello\n' > hello.sh
fgraph commit T-0001 --message "feat: add hello.sh"
# committed T-0001 of S-0001 at <sha>
fgraph complete T-0001 --commit "$(git rev-parse --short HEAD)"
# hello
# completed T-0001 of S-0001 at <sha>
```

## Register the rule

This knowledge line is the domain rule: a term and a decision that governs hello.sh.

```sh
fgraph note S-0001 --decision "hello.sh prints one line and nothing else" \
  --governs hello.sh --about greeting
# noted S-0001
cd -
# <path>
```

## Land and verify

The land merges the branch to main, and wants --message since development.merge = merge-commit.
The one who closes the Story runs its criterion and answers it.

```sh
fgraph land S-0001 --message "feat: hello.sh prints hello" 2>&1
# landed S-0001 at <sha>
# run: sh hello.sh runs -> it prints hello
# fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate COMMAND
sh hello.sh
# hello
fgraph verify S-0001 --yes "sh hello.sh printed hello"
# verified S-0001
```

## Read it back

The file now says which line governs it, and the status shows the Story completed.

```sh
fgraph about hello.sh
# Governed by
#   decision  <date>  S-0001#1  hello.sh prints one line and nothing else
# S-0001  <sha>  Raise the greetings hello.sh prints from none to one
#   T-0001  <sha>  Add hello.sh, which prints hello
fgraph status
# Backlog (0)
# In Progress (0/3)
# Completed (1)
#   S-0001  <sha>  Raise the greetings hello.sh prints from none to one
```

## Read next

The states a Feature, a work item and a Task pass through, what each holds in each state and the
forms a work item may take are on one page: [docs/lifecycle.md](lifecycle.md).
