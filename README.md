# Relnora

A runnable first slice of a local SQL client and integrated physical data modeler. Requires Python 3.10+ and a modern browser. No package install or external credentials.

```sh
python3 server.py
```

Open http://127.0.0.1:8765. Use `python3 server.py --port 9000` for another port.

The first launch creates `data/studio.sqlite`, a persistent commerce sample with customers, products, orders and line items. SQL changes persist across restarts. To start fresh, stop the server and delete that file.

- Browse tables and row counts; click a table to query it.
- Run a single SQLite statement using Run or Cmd/Ctrl+Enter. Results display up to 1,000 rows and export to CSV. SQL changes commit automatically; failed statements roll back. Queries have a five-second execution limit.
- Switch to Data modeler to see columns, primary keys and foreign key connections. Drag table headers; positions and the last query persist in the browser.
- Create tables with typed columns, primary keys, required fields and foreign keys to existing primary keys. Creation applies directly to the database. The generated DDL is placed in the SQL editor for inspection; it has already been executed.
- Schema refresh reflects changes made through SQL.

Validation: `python3 -m unittest discover -s tests -v`.

## Scope and limitations

This is a local development tool bound to loopback, with no authentication. It executes user-entered SQL with the process's filesystem privileges; run it only for trusted local users and sample data. Do not expose it through a public proxy. There is no read-only mode, destructive-query confirmation, undo, multi-statement execution, explicit transaction workflow, large-result paging or binary result support. Creating a table with multiple independent PK checkboxes is rejected by SQLite; composite keys can be created with SQL. The modeler supports creating tables and displaying existing relationships; altering or deleting objects is currently done with SQL. Layout is browser-local, and self/cyclic relationship routing is basic.

Desktop packaging, remote engines/connections, logical modeling, catalog documentation, shared workspaces, enterprise identity and AI are future scope. No AI provider is bundled. The app uses Python's standard library and plain HTML/CSS/JavaScript.

No GitHub remote was configured when this project was initialized. Set an authorized destination before publishing.

## License

Relnora's project source code and documentation are licensed under the
[Apache License 2.0](LICENSE) (`Apache-2.0`). The complete, unmodified license text
comes from the [Apache Software Foundation](https://www.apache.org/licenses/LICENSE-2.0.txt).
The bracketed fields in its appendix are part of the canonical example, not a
project copyright attribution.

### Dependency and bundled-code review

The current source tree has no third-party package dependencies, vendored
libraries, downloaded fonts, or bundled runtime binaries. The frontend uses
plain HTML, CSS and JavaScript with system fonts. The backend and tests import
only Python standard-library modules (plus the project's own `server` module).

Python is an externally installed runtime with its own
[license terms and third-party notices](https://docs.python.org/3/license.html).
SQLite is used through Python's `sqlite3` module; its deliverable library code is
[dedicated to the public domain](https://sqlite.org/copyright.html).
No dependency licensing incompatibility was identified in this source-only
project. Apache 2.0 applies to this project's code, not to external runtimes.
Any future distribution that bundles Python, SQLite, or other dependencies
should retain the licenses and notices required by the actual bundled artifacts.
