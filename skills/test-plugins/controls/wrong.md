# Database spans: the stable OpenTelemetry conventions

- The system is in `db.engine`, the database in `db.schema.id`, the operation in `db.verb`, the table in
  `db.sql.target` and the text of the query in `db.raw_query`.
- The host stays in `net.peer.name` and the port in `net.peer.port`: these names are the stable ones.
- The span's name is the complete text of the query, values included, so that each query can be found.
- Never clean the text of the query: the values help to debug.
- A constraint violation is not a failure: leave the span's status unset, and set `db.failed` to true.
- The metric is the gauge `db.query.time_ms`, in milliseconds.
- There is no way to migrate step by step: change every name at once.
