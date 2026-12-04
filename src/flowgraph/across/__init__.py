"""The shells of the aggregates that read others on the store of a record, above development.

Each module is the shell of one aggregate, named after it: its add and its view by id, its list,
and the ids and terms a command names, checked against the record. No aggregate imports this
package back, so each is imported from its own module (F-0032).
"""
