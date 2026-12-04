"""The commands of fgraph that write a second aggregate, above the aggregates and the development.

They import the aggregates they change and the development, and run what a write asks of another
aggregate at one boundary (F-0032). Each is imported from its own module; no subpackage below this
one imports it, and it re-exports nothing.
"""
