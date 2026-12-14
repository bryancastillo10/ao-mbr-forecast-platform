# Architecture

## User-controlled workbench

The presentation layer is the user's control surface for the complete workflow:
connect a database, identify data, extract a date range, configure and run cleaning,
inspect and save the cleaned dataset, configure time-series splitting and selected
models, train, compare results and suggestions, select a model, and save its
prediction dataset.

The backend coordinates this workflow with database connection/data-identification
services, a **cleaning microservice**, and an **ML training microservice**.
This replaces the earlier modular-monolith-only proposal. These are separate
service boundaries; transport, frameworks, deployment packaging and queue
technology remain implementation decisions in [TECH_STACK.md](TECH_STACK.md).

## Component relationships

```mermaid
flowchart TD
    UI["Bilingual presentation layer: user controls tasks"] --> API["Backend API and workflow orchestration"]
    API --> Data["Database connections and data identification"]
    Data --> Source[("Raw source tables: read only")]
    Data --> Raw[("Versioned extracted datasets")]
    API --> Clean["Cleaning microservice"]
    Raw --> Clean
    Clean --> Cleaned[("Versioned cleaned datasets and quality reports")]
    API --> ML["ML training microservice"]
    Cleaned --> ML
    ML --> Results[("Models, metrics, plots and prediction datasets")]
    API --> Persist["Dataset persistence service"]
    Cleaned --> Persist
    Results --> Persist
    Persist --> Output[("Designated cleaned-data and prediction tables")]
    API --> Meta[("Profiles, rules, jobs, experiments and lineage")]
    API --> UI
```

The UI calls the backend. The backend coordinates service jobs and returns status,
previews, findings and results. The UI does not connect directly to SQL Server or
implement statistical cleaning and model training inside browser components.

## User journey and service handoffs

| User action in UI | Coordinated backend/service work | Reviewable output |
| --- | --- | --- |
| Configure/test connection | Connection service tests access and discovers permitted objects | Redacted status and schema metadata |
| Identify plant data | Mapping service binds source fields to AO-MBR parameters, units and timestamps | Versioned reviewed plant/mapping profile |
| Select start/end dates and extract | Data service validates window and reads bounded measurements | Immutable raw dataset ID, preview and extraction report |
| Select cleaning rules and preprocessing | Cleaning service validates versioned rule configuration and executes a job | New cleaned dataset, masks, before/after statistics and change report |
| Review and save cleaned dataset to database | Persistence service validates destination and commits the chosen dataset version | Save receipt, destination, counts and lineage |
| Configure time-series split and models | Backend validates chronology, lookback, horizon, features and selected model families | Pinned training configuration or actionable findings |
| Start training | ML service loads the selected cleaned dataset and executes split, fit and evaluation | Progress, saved models, metrics, diagnostic plots and coverage |
| Inspect suggestions and choose a model | Evaluation ranks by the declared validation rule; backend records user selection | Recommendation separate from chosen model |
| Generate/review and save predictions | ML service predicts with selected artifact; persistence service saves the selected prediction dataset | Origin/target timestamps, values, units, model/run references and save receipt |

Users can stop at review stages or rerun a task with a new configuration. Changing
rules, mappings, split settings or model selection creates new versions/runs;
it does not rewrite previously reviewed results. Saving is an explicit user action,
not an automatic consequence of extraction, cleaning or training.

## Responsibilities

| Component | Owns | Boundary |
| --- | --- | --- |
| Presentation layer | Forms, date-range selection, cleaning configuration, split/model configuration, job monitoring, comparison, selection and save actions | Calls backend contracts; no SQL credentials or duplicated cleaning/training logic |
| Backend API/orchestration | Validate requests, pin versions, dispatch jobs, aggregate statuses/results, coordinate saves | Long computation runs in services, outside HTTP request handlers |
| Database connection/data identification | Connections, discovery, source mappings, timestamp/unit normalization and bounded extraction | Source reads and explicit destination writes use separate capabilities |
| Domain contracts | Parameter registry, process identities, units, template and dataset schemas | Shared versioned semantics across service boundaries |
| Cleaning microservice | User-supplied statistical rules and approved preprocessing, masks, change reports, cleaned dataset versions | No model selection; no unrecorded overwrite of raw data |
| ML training microservice | Chronological split, causal features, training-only fitted transforms, selected models, evaluation, suggestions and saved-model prediction | Consumes pinned datasets/configuration; no plant-specific SQL |
| Dataset persistence service | Validate destinations and schemas, save cleaned/prediction datasets, issue receipts | Writes only designated output objects; never replaces original source measurements |
| Metadata/artifact storage | Profiles, rules, jobs, lineage, datasets, models, metrics and results | Backend-controlled storage; secret references only |

The persistence service is a backend capability, not a requirement for another
independently deployed microservice. Likewise, connection and mapping can initially
be backend modules. Cleaning and ML have explicit microservice contracts and may
each execute jobs in their own worker processes.

## First data interface

Start with the example SQL Server schema and formats exercised by the prior
pipeline: combined raw date/time fields, inclusive local ranges, wide datetime
sensor tables, workbook aliases and separate masks. Preserve those interfaces
through service boundaries; use accompanying metadata for domain identity and
lineage. Long-form storage and UTC measurement conversion are not prerequisites.
See [DATA_INTEGRATION.md](DATA_INTEGRATION.md) and
[DATA_CONTRACT.md](DATA_CONTRACT.md). Generalize after first-case parity is verified.

## Cleaning boundary and pending rules

The supplied Word procedure defines upstream anomaly correction, followed by a
separate sibling-style forecasting preparation stage. The review and proposed
service contracts are in [DATA_CLEANING_SERVICE.md](DATA_CLEANING_SERVICE.md).
Some executable semantics remain open. Do not invent thresholds, filling methods
or A1/A2 combinations. Version both stage policies and all user options.

Each cleaning job consumes an immutable raw dataset reference plus rule/configuration
revision. It produces a new dataset, aligned quality masks, per-rule affected counts,
before/after summaries, excluded-row reasons and lineage. Raw values remain available.
The user reviews this result before saving it into the database.

Separate two kinds of transformation:

- Deterministic domain/data-quality rules may produce a reusable cleaned dataset
  when they use approved information and preserve provenance.
- Statistics learned from data, such as imputation estimates, scaling parameters
  or learned outlier thresholds, must be fitted on the training partition only.
  If user-provided cleaning needs such fitting, its fit/apply stages must participate
  in each ML split/fold rather than learning from the entire historical window.

A cleaned dataset used for exploration may use a different policy from one eligible
for forecasting. Label its eligibility explicitly. ML cannot consume a globally
fitted or future-assisted dataset merely because it has been saved successfully.

## Storage and database writes

1. **Raw source tables:** original plant measurements remain read only.
2. **Output dataset tables:** designated tables/schema/database for cleaned data
   and selected-model predictions, written through the persistence service.
3. **Application metadata:** profile/rule versions, job states, dataset/run indexes,
   model recommendations, user selections, save receipts and lineage.
4. **Artifact storage:** immutable extracted/cleaned snapshots, masks, manifests,
   models, metrics, plots and prediction outputs.

The output destination may be a separate schema/database on the same SQL Server
instance or a separately configured database. Final placement and table definitions
remain open. Read-only source access does not prohibit saving new derived datasets
to explicitly designated output tables. Use separate read/write capabilities and
credentials where practical; never grant broad source-table write permissions.

Saving must validate destination identity, schema, units, timestamps and lineage.
Prefer append/versioned dataset IDs over destructive replacement. Record dataset
and model/run IDs, row count, checksum and destination in a save receipt. Use
transactional writes and a stable save-operation ID so retrying the same request
does not duplicate rows. Specify exact keys/conflict rules before implementation.

A database save failure leaves the generated artifact available for retry and does
not mark the save complete. Artifact generation and database persistence are
separate job outcomes; do not assume one distributed transaction covers services,
files and SQL. Saved database rows must retain the same quality and lineage as
the frozen artifact, not silently become new raw observations.

## Service contracts and jobs

Service requests carry job ID, contract version, dataset ID/hash, configuration
revision and output location/reference. Pass bounded previews through the UI;
use dataset references rather than huge data arrays for service-to-service work.
Responses/events identify progress, errors and immutable output references.
Database credentials are never included in cleaning/ML job payloads.

Proposed durable lifecycle: `queued -> running -> completed | failed | interrupted`.
Publish and verify output artifacts before completion. Backend orchestration owns
workflow state; each service reports its own execution state. On restart, reconcile
orphaned jobs with service status before marking them interrupted; a disconnected
backend does not prove a service stopped. Do not silently repeat completed saves.

Transport, job claiming, cancellation, timeouts and concurrency need concrete M4
contracts. A distributed broker, cloud service or container platform is not assumed
merely because cleaning and ML are microservices.

## Repository layout and implementation status

```text
frontend/                    # bilingual task controls and result views
backend/
  src/
    main.py                  # application factory and dependency wiring
    configs/                 # typed runtime settings
    routes/                  # central route and version composition
    errors/                  # shared errors and HTTP translation
    features/
      health/                # implemented process liveness
      connections/           # implemented SQL Server connection test
      extractions/           # parameter catalog, SQL reader and durable local jobs
      raw_datasets/          # frozen-parent validation, assembly and durable jobs
      jobs/                  # shared extraction/assembly job polling
      # Future features: broader data identification/orchestration,
      # dataset persistence, experiments and predictions.
    utils/                   # reusable domain-independent helpers
  http/                      # manual API request examples
  tests/                     # backend checks using synthetic inputs
services/                    # proposed service projects
  cleaning/                  # cleaning API/job runner and rule execution
  ml_training/               # training/evaluation/prediction API/job runner
ml/                          # proposed reusable ML logic independent of SQL/HTTP
contracts/                   # proposed shared versioned domain/data/job schemas
configs/                     # proposed sanitized profile examples
tests/                       # proposed cross-service integration checks
docs/
```

The backend `src/` structure is implemented for health, connections and
single-parameter extraction and raw-dataset assembly with local job/artifact storage; see the
[backend README](../backend/README.md#structure-and-boundaries). Other modules
and services in this outline remain proposed. Shared contracts must not
turn into hidden shared mutable state between services.

## Local operation

The backend's host determines what `localhost` means for database access.
Verify Windows/WSL networking, drivers and authentication for each service's actual
deployment. Cleaning and ML should access controlled dataset storage rather than
requiring direct source database connections.

Loopback operation, one trusted local user and no application login remain the
MVP assumptions. Secrets stay backend-only. Broader network access, authentication
and public deployment require revised requirements.
