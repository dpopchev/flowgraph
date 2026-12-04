"""The store of a record: its reads and writes, each bound to its directory, kept as its files.

It builds the aggregates the record holds, so it sits above them and none imports it back (F-0032);
each is imported from its own module: store, queue and queue_file.
"""
