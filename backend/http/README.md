# Manual API requests

Start the backend with `make -C backend dev`. Open an `.http` file in an
HTTP client that supports this format, such as VS Code REST Client or a
JetBrains HTTP Client, and run each request separately.

- [health.http](health.http): liveness and OpenAPI.
- [connections.http](connections.http): default and named profile requests.
- [extractions.http](extractions.http): parameter catalog, repeated single-parameter
  extraction, job polling and invalid-range examples. Requires a backend-approved
  SQL Server mapping for successful production extraction.
- [demo-extractions.http](demo-extractions.http): synthetic SQLite extraction
  using `demo-source` and the explicit `demo-sensors` mapping. See
  [demo setup](../README.md#test-extraction-with-the-local-demo-database).
- [raw-datasets.http](raw-datasets.http): assembly of completed single-parameter
  extractions, shared job polling and selection validation errors. Replace the
  placeholder UUIDs with actual completed extraction dataset IDs.

Each file defines `baseUrl`; adjust it if the local server uses another port.
The connections file also defines `connectionId`. Profile IDs refer to settings
on the backend. Never put credentials or connection strings into these files.

Health examples need no database. SQL Server connection success requires a
backend profile, ODBC Driver 18, trusted TLS, and access to the intended server.
For the named `demo-source` request, generate the SQLite file with `make demo-db`,
configure `AO_MBR_SQLITE_DEMO_PROFILES__DEMO-SOURCE__PATH=.local/demo-source.sqlite3`
in `backend/.env`, and restart the backend. This profile opens the file read-only
and reports `engine: "sqlite"`; it does not test SQL Server connectivity.
The default request `{}` still selects the configured default profile.

Expected status/codes appear in comments. These are manual examples, not
automated assertions. Automated regression checks run with `make -C backend check`.
No deliberate 500 endpoint is exposed; synthetic tests exercise server failures.
