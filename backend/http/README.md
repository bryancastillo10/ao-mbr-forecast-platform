# Manual API requests

Start the backend with `make -C backend dev`. Open an `.http` file in an
HTTP client that supports this format, such as VS Code REST Client or a
JetBrains HTTP Client, and run each request separately.

- [health.http](health.http): liveness and OpenAPI.
- [connections.http](connections.http): default/named profile requests and
  expected validation, unknown-profile, routing, and method errors.

Each file defines `baseUrl`; adjust it if the local server uses another port.
The connections file also defines `connectionId`. Profile IDs refer to settings
on the backend. Never put credentials or connection strings into these files.

Health and request/routing error examples need no database. Default/named
connection success requires backend profile configuration, ODBC Driver 18,
trusted TLS, and access to the intended SQL Server. A configured probe can return
a documented 503 code when those prerequisites fail. The unknown-profile example
assumes its ID is neither configured nor the default.

Expected status/codes appear in comments. These are manual examples, not
automated assertions. Automated regression checks run with `make -C backend check`.
No deliberate 500 endpoint is exposed; synthetic tests exercise server failures.
