# Agents

`fgraph mcp` is a stdio server of the Model Context Protocol that an agent session starts. Each call
is a run of fgraph in the directory it names, the checkout of main or the worktree of a work item;
a refusal comes back as its one line. The calls of the tools that write
run on a thread for each directory they name, by its real path: the calls of one directory run one
after the other, in the order read, and those of two directories side by side, so a write on main is
not held by the gate of a commit in a worktree. A read is answered while a write runs once that write is 2 seconds old, before the
reply of the write; a read sent behind a quicker write waits for it, so a move and the read sent with
it stay in order (B-0224). The server writes nothing itself and ends when its input
closes.

## Serve it

The record it is tried on is the smaller path, with the development off (no config): git makes the
repository, fgraph the record and one work item with one Task, started.

```sh
git init -q -b main
fgraph init
# record: <path>/.fgraph
# gitignore: added /local/ to <path>/.gitignore
# fgraph delivery prints what each command of the record runs
fgraph add story "Raise the greetings hello.sh prints from none to one" --given "a checkout" --when "sh hello.sh runs" --then "it prints hello"
# added S-0001
fgraph add task "Add hello.sh, which prints hello" --parent S-0001 --output "created: hello.sh"
# added T-0001 to S-0001
fgraph start S-0001
# started S-0001
```

Give the server to Claude Code from the repository:

```sh
claude mcp add fgraph -- fgraph mcp
```

This is the local scope, kept for you alone; `--scope project` writes a `.mcp.json` the repository
tracks. The session then lists the tools as `mcp__fgraph__<name>`; its initialize reply names the
tool context, `mcp__fgraph__context`, as the one to call at the start of a session.

## The tools

Each tool runs the command of its name and gives back what it prints; the order is that of
`tools/list`. No tool takes the approval of a landing (S-0160).

Every tool refuses, as an error of the tool and with no command run, an id, a name, a key, a
value, a title, a kind of relation or a ref that begins with a dash, since the command would read it
as a flag: for an id, "refused: X is no id of an item: an id does not begin with a dash", and for a
title, "refused: X is no title of an item: a title does not begin with a dash" (B-0250), and for a
ref, "refused: X is no ref of a line: a ref does not begin with a dash". A text after a flag (a
note, a reason, a message, a description) is kept as written; a title or a value that must begin
with a dash is given on the command line.

- `mcp__fgraph__status`: the items of the record by bucket; backlog true lists the whole Backlog
- `mcp__fgraph__brief`: the brief of a work item
- `mcp__fgraph__show`: a work item, a Feature, a term or one knowledge line by its ref (`S-0001#2`)
- `mcp__fgraph__knowledge`: the knowledge lines of the record; unplaced true, the lines placed on no side alone
- `mcp__fgraph__about`: the links of a work item, a Feature, a term or a file; domains true, of a term, each domain of the regions of `about.regions`, which `mcp__fgraph__config_set` may set to folders of the repository root and refuses for a folder that holds no file, leaving out the files under the paths of `about.exclude`, a key `mcp__fgraph__config_set` and `mcp__fgraph__config_unset` refuse as the developer's to set and to clear, that holds a home of it, with the class named after it and its fields, or the classes it defines, or for a folder of text files named after it its `headings` and its `labels`, the first 10 of each with the count of the rest, a name read as a role of a package left out, with the `shapes` the domains differ in and the classes of other names that share one, and under each domain its `actions`, the moves that return the term in its next state, under `states`, each with the commands that run it, whether they call it themselves or through a private function or another move, and its updates, and its `relations`, the functions that relate the term to another term and the domains that relate to it, and the fields that name a type of another term, and under a folder of text files its `references`, the labels it refers and the files it inputs of the folders of other terms and the folders that refer to it; with `id` `[]` and domains true, no term, the `shapes` that two domains hold under different names, each with its `fields`, its `domains` and its `classes`, the first 10 shapes and the count of the rest
- `mcp__fgraph__context`: the context of the record for the start of a session, as `fgraph context` prints it
- `mcp__fgraph__shortfall`: where the record falls short of its vocabulary, as `fgraph shortfall --format json` prints it, the files under the paths of `about.exclude` not read
- `mcp__fgraph__tracker_plan`: what the counterpart of each Feature and work item would take, as `fgraph tracker plan` prints it; no call to the tracker, nothing written
- `mcp__fgraph__tracker_drift`: each change made in the tracker since the last push, as `fgraph tracker drift` prints it; it reads the tracker and writes nothing
- `mcp__fgraph__tracker_push`: create the counterparts of the record in its tracker, as `fgraph tracker push` does; under `tracker.approver = developer` it refuses, the developer running `fgraph tracker push` on the command line; it writes the tracker and the record
- `mcp__fgraph__tracker_pull`: list the drifts asked as `fgraph tracker pull` prints them, and answer the items named in `ids` by the argument `answer`, `keep` or `take`; with no answer it follows `tracker.resolution-text`, which the developer alone sets, so with no argument it answers every item where that key is `record` or `tracker` and lists the drifts asked where it is `ask`; it writes the tracker or the record, and an answer with no id is refused
- `mcp__fgraph__start`: start a work item or a Task
- `mcp__fgraph__hand`: hand a started work item to an agent
- `mcp__fgraph__block`: block a work item or a Task with its reason
- `mcp__fgraph__unblock`: unblock it
- `mcp__fgraph__note`: note a finding, a decision, a deviation or progress, with the files it governs
- `mcp__fgraph__place`: set the side of a knowledge line, project or process, once; a line holding its side is refused
- `mcp__fgraph__commit`: commit the work of a started Task
- `mcp__fgraph__complete`: complete a Task at its commit, refused when its check fails, a work item once its Tasks are completed, a Feature, or a Risk by its answer and decision, its unfinished Tasks removed (S-0327)
- `mcp__fgraph__sync`: merge main into the branch of a started work item, run in its worktree
- `mcp__fgraph__land`: land a work item on main
- `mcp__fgraph__verify`: keep the answer of the closing of a completed work item
- `mcp__fgraph__add_feature`: add a Feature
- `mcp__fgraph__add_story`: add a Story
- `mcp__fgraph__add_upkeep`: add an Upkeep
- `mcp__fgraph__add_bug`: add a Bug
- `mcp__fgraph__add_spike`: add a Spike
- `mcp__fgraph__add_risk`: add a Risk, with its trigger and impact
- `mcp__fgraph__add_task`: add a Task of a work item
- `mcp__fgraph__add_term`: add a term; of a term of the process its answer holds a second text, the warning that it cannot be removed or renamed, and it stays on the side of the process
- `mcp__fgraph__amend`: rewrite parts of a work item, a Feature or a Task, or, with about alone, the terms of a completed work item, or, with means, the meaning of a term, or, with name, the name of a term, or, with side, the side of a term, project or process
- `mcp__fgraph__remove`: remove a work item, a Task, a Feature or a term (by its name), with its reason
- `mcp__fgraph__reorder`: put a work item or a Feature of the Backlog before another
- `mcp__fgraph__release`: print the next version of main with why; with yes, patch, minor (`--minor`) or version it tags; under delivery.approver = developer a release that tags is refused, since no tool takes --approved
- `mcp__fgraph__goal`: print the /goal line of a Feature
- `mcp__fgraph__config_show`: list every key of the configuration
- `mcp__fgraph__config_set`: set one key of the configuration; it refuses development.approver, development.gate, delivery.push, delivery.bump, delivery.install, development.lint, tracker.token-file, tracker.resolution-text, delivery.main and delivery.approver, tracker.name, tracker.organization, tracker.project, tracker.area, tracker.team and tracker.iteration, development.enabled, development.merge, delivery.tag, delivery.install_at, development.mode, git.commit, about.exclude and tracker.approver, the developer's to set
- `mcp__fgraph__config_unset`: clear one key of the configuration to its default; it refuses the keys config_set refuses, the developer's to clear
- `mcp__fgraph__terms`: list the terms of the record as one JSON list with their relations
- `mcp__fgraph__relate`: relate a term to another, is-a, part-of or by a term of the category relation, or with remove take that relation back

The add tools of a work item and a Feature answer, for an add given no term, the line
`fgraph: warning: ID is about no term: tag it with fgraph amend ID --about TERM` as a
second text of the result, the add still ok (S-0215).

The tool land, of a landing that completes its work item with no `development.gate`, answers the
line `fgraph: warning: nothing was checked: gate: off -- fgraph config set development.gate
COMMAND` in a second text of the result, the landing still ok (S-0407). A landing that exits
non-zero is refused with its error line, not with this one. Under `delivery.tag` close or
feature-close, a landing that makes its tag answers after that line the two lines of the tool
release, of the install and of the push, each where its step is off, before any error line
(S-0408).

The tool release, of a release that makes its tag, answers the same way, in a second text of the
result, `fgraph: warning: nothing was installed: install: off -- fgraph config set
delivery.install COMMAND` where `delivery.install` is not set and `fgraph: warning: main and the
tag were not pushed: push: off -- fgraph config set delivery.push true` where `delivery.push` is
false (S-0407). The plan of a release says neither.

## Commands no tool serves

Each command of fgraph that no tool serves is one line below, with the reason it stays on the
command line. The test tests/functional/test_agents_no_tool.py holds these lines against the
commands of the parser and the tools of the server.

- `fgraph init`: the developer decides it once for a repository.
- `fgraph watch`: it is a live display that does not return.
- `fgraph scope`: the write guard runs it, not a session.
- `fgraph graph`: it exports the whole record as one JSON document another tool reads.
- `fgraph flow`: it prints a view for a person to read.
- `fgraph seed`: it builds a sample for a person.
- `fgraph delivery`: it prints a view for a person to read.
- `fgraph mcp`: it is the server itself.
- `fgraph record push`: it writes a remote, a main that takes pull requests.

The flags no tool takes stay on the command line as well:

- `-d` and `--dir` of `fgraph`, the folder of the record, given before the command: each tool takes its `directory` in its place;
- the approval of a landing, `--approved` of `fgraph land`, is the developer's (S-0160);
- the approval of a release, `--approved` of `fgraph release`, is the developer's (S-0160);
- the display flags of `fgraph status`, `--all`, `--times`, `--board` and `--short`;
- `--budget` of `fgraph context`;
- `--slug` of `fgraph start`;
- `--since` of `fgraph shortfall`;
- `--resolution` of `fgraph tracker pull`, whose values a tool takes as `keep` and `take`;
- `--format` of the listing commands (`show`, `about`, `brief`, `knowledge`, `terms`, `status` and
  `shortfall`): each tool answers in the one format its command gives and takes none.

## Read a brief and keep a line

At the start of a work item a session reads its brief, keeps a decision that governs the file it is
about, then reads the file back with about. A session sends these messages itself; the block is
what `fgraph mcp` answers on a pipe, one message a line, run in the directory of the record. Every
call names `.`, read from the directory the server runs in: give an absolute path to name another,
as a session in the worktree of a work item names that worktree.

```json
{"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "a-client", "version": "1"}}}
{"jsonrpc": "2.0", "method": "notifications/initialized"}
{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
{"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "brief", "arguments": {"directory": ".", "id": "S-0001"}}}
{"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "note", "arguments": {"directory": ".", "id": "S-0001", "kind": "decision", "text": "hello.sh prints one line and nothing else", "governs": ["hello.sh"]}}}
{"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "about", "arguments": {"directory": ".", "id": "hello.sh"}}}
```

The reply to id 3 is `noted S-0001`, and the reply to id 4 lists that decision under
`governed_by` of hello.sh.
