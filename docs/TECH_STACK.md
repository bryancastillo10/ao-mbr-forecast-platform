# Technology stack

## Status

The user has selected the preferred languages, development tools and libraries
below. The frontend dependencies are installed and pinned in
`frontend/package.json` and `frontend/bun.lock`; its build and lint checks were
validated in WSL with Node 24.0.0 and Bun 1.4.5. See
[frontend setup](../frontend/README.md). The backend is initialized on WSL Ubuntu
22.04 with pyenv-managed Python 3.15.2,
Poetry 2.5.2, FastAPI and Pydantic. Dependencies are pinned in
`backend/pyproject.toml` and `backend/poetry.lock`; see
[backend setup](../backend/README.md). Other stack entries remain project
choices requiring environment and dependency validation.
Remaining proposals and compatibility questions are listed separately.

## Preferred stack

| Area | Selected technology | Responsibility |
| --- | --- | --- |
| Backend services | Python | Backend orchestration, data integration and persistence |
| Cleaning and ML services | Python | Statistical cleaning, preprocessing, training, evaluation and prediction |
| Python version management | pyenv | Manage and pin the interpreter used by development and services |
| Python dependency management | Poetry | Declare dependencies, resolve/lock versions and manage project environments |
| Backend/service APIs | FastAPI | Typed HTTP boundaries for backend, cleaning and ML services where HTTP is used |
| Type validation | Pydantic with Python type annotations | Validate requests, responses, configurations and service contracts |
| Data processing | pandas, NumPy | Tabular/time-series preparation and numerical operations |
| Python plots | Matplotlib | Saved data-quality, evaluation, prediction and residual figures |
| Classical ML | scikit-learn | Baselines, Ridge, Random Forest, preprocessing and evaluation |
| Boosted trees | XGBoost | XGBoost model training and prediction |
| Sequence models | LSTM with a framework to be selected | Sequence preparation, training, evaluation and inference |
| Frontend | React + Vite + TypeScript | Bilingual task controls, forms, job monitoring and results |
| UI components | shadcn/ui | Shared accessible interface components and consistent styling |
| Frontend state | Zustand | Client-side workflow, configuration and UI state |
| Frontend server state | TanStack React Query | Backend query caching, cancellation, refetching and mutation lifecycle |
| React charts | Recharts | Interactive data exploration, training/evaluation and prediction charts |
| Icons | Lucide for React | Consistent interface icons |
| Internationalization | i18next + react-i18next | Translation catalogs and language switching for en and zh-TW |

Recharts is the single selected React chart library. Matplotlib serves Python
artifact generation; Recharts serves interactive browser views. They share
parameter identities, units and time semantics rather than duplicate domain logic.

LSTM names a model architecture, not a complete dependency stack. Select one
framework, such as PyTorch or TensorFlow/Keras, before implementing LSTM support.
Its Python version, CPU/GPU runtime and serialization requirements remain open.

## Python environment and dependency conventions

- Use pyenv to select a supported Python interpreter. Commit the selected
  interpreter version in `.python-version` once validated.
- Use Poetry with `pyproject.toml` and committed `poetry.lock` files as the
  authoritative dependency definitions. Do not maintain a parallel hand-edited
  `requirements.txt` as a second source of truth.
- Configure Poetry environments to use the pyenv-selected interpreter.
- Declare runtime and development/test dependencies explicitly. Keep cleaning
  and ML dependencies with their owning services; backend orchestration should
  not require a deep-learning runtime merely to start.
- The backend owns `backend/pyproject.toml`, `backend/poetry.lock` and an
  in-project virtual environment. Cleaning and ML will own separate Poetry
  projects when implemented. Keep shared contracts versioned and compatible.
- Record interpreter, dependency and model-framework versions in run manifests.
- Do not install drivers, packages or environments as part of this M0 document edit.

## Microsoft SQL Server access

Microsoft SQL Server is the initial database engine. The planned Python access
path is **pyodbc with a compatible Microsoft ODBC Driver for SQL Server**.
Verify the driver release, Python adapter, target OS, authentication, connection
options and deployment identity together before fixing installation instructions.
SQLAlchemy Core remains an optional query/discovery abstraction, not a replacement
for the native driver.

Connection and data-identification services own source access. Source tables are
read only; backend persistence separately writes cleaned and prediction datasets
to designated output tables. Cleaning/ML computation receives dataset references,
not database credentials or hardcoded plant SQL.

The operating-system ODBC driver is a host prerequisite, not a Python package
installed by Poetry. Driver setup and a bounded connectivity probe belong in M1/M2.

## Frontend conventions

Use shadcn/ui components with the styling setup required by the selected version;
Tailwind CSS is the planned styling foundation. Keep React code in TypeScript,
with shared API types and validated backend contracts.

Use Zustand for client-side state such as current workflow, form configuration,
selected dataset/model IDs and display preferences. Backend jobs, saved datasets
and model records remain authoritative server state. Do not place database secrets
in Zustand, browser persistence or frontend logs.

TanStack React Query is adopted for centralized server-state fetching under
issue #7. Native Fetch remains the shared HTTP transport; feature API modules
validate response contracts and define query keys. The application has one query
client/provider, with 30-second freshness, no focus refetch and no automatic query
or mutation retries. Feature-specific invalidation and polling belong with the
owning feature. See [frontend API conventions](../frontend/README.md#api-fetching-and-server-state).

Use Recharts for time-series and result views with explicit units, time ranges,
quality distinctions and observed-versus-predicted labels. Use Lucide React icons
with accessible labels where meaning is not already conveyed by text.

Use i18next with react-i18next for English (`en`) and Traditional Chinese (`zh-TW`).
Keep user-facing strings in translation catalogs and preserve canonical parameter
IDs across languages. Normalize locale input such as `zh-tw` to `zh-TW` at the
application boundary.

## Extraction implementation decisions

Single-parameter extraction uses Python's standard-library SQLite for version-1
job metadata and mapping-revision hashes, with a separate SQLite ownership lease
and one local worker thread. Source I/O runs outside the request lifecycle;
restart reconciliation requires exclusive worker ownership. This narrowly adopts
local metadata persistence for extraction, without settling other services'
storage or transport.

Artifacts use immutable exact-value CSV, typed raw-record JSONL and JSON manifests
with SHA-256 checksums. This avoids adding scientific/Parquet dependencies to the
backend and preserves raw numeric text and local microsecond timestamps. JSON
previews are approximate numeric displays. Parquet remains a future service
decision. See [backend operation and limits](../backend/README.md#single-parameter-extraction)
for validation, restart and backup behavior. No lockfile changes are needed.

## Supporting proposals still open

| Area | Proposal | Decision gate |
| --- | --- | --- |
| Application metadata | SQLite with migrations and a repository layer | Verify backend/service write contention, recovery and backup |
| Secret storage | OS credential store through a backend interface | Verify availability on chosen Windows/WSL runtime |
| Dataset artifacts | Parquet plus JSON manifests; optional CSV export | Verify types, timezone/precision and lineage round trip |
| Service execution | Local cleaning and ML microservices with job runners | Select transport, progress reporting, cancellation and restart reconciliation |
| Dataset database writes | Backend persistence adapter | Confirm destinations, keys, transactions and retry behavior |
| Verification | Python tests/lint, TypeScript checks and focused browser E2E | Select tools and verified commands during implementation |
| Frontend dependency management | Bun 1.4.5 with committed bun.lock | Selected and validated for frontend; Poetry manages Python dependencies only |

## Host and deployment

Development currently uses a WSL-backed workspace; this does not settle runtime
deployment. Confirm the target OS, pyenv setup, SQL authentication and ODBC driver
before publishing setup commands. Native Windows and WSL must each be evaluated
against the actual database-access requirements. Containers remain deferred.

A host acceptance probe must use the managed Python environment to verify driver
availability, read-only login, discovery and bounded extraction. Also verify
separate output-table write permissions before enabling dataset saves.

## M1 validation checklist

- [ ] Confirm target runtime OS, pyenv approach and SQL authentication.
- [x] Pin backend Python 3.15.2 with pyenv and configure Poetry to use it.
- [ ] Create pyproject/Poetry lockfiles for the agreed service boundaries.
- [ ] Pin Node, frontend package manager and frontend dependency lockfile.
- [x] Initialize FastAPI and typed validation; verify health requests.
- [ ] Initialize React/Vite/TypeScript with shadcn/ui, Zustand, Recharts and Lucide.
- [ ] Verify pyodbc/native ODBC compatibility on the target host.
- [ ] Initialize i18next/react-i18next with en and zh-TW translation catalogs.
- [ ] Select secret storage and metadata persistence.
- [ ] Define local service startup and dataset-reference exchange.
- [ ] Add verified install, start, lint/typecheck and test commands and CI.

Pin compatible pandas, NumPy, Matplotlib, scikit-learn and XGBoost versions with
the owning services. Select and validate LSTM framework/runtime dependencies
before sequence-model implementation. Record adopted details and evidence in the
owning service README. A central decision log has not yet been created.
