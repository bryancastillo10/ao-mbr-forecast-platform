# AO-MBR Workbench Platform

A locally deployed machine learning workbench for AO-MBR wastewater treatment
time-series data. Engineers will connect a plant database, map measurements to
shared AO-MBR concepts, inspect data quality, train and compare models, select a
model, and review predictions in English or Traditional Chinese.

## Current status

**M0 — Project planning and documentation.** This repository contains specifications,
not a runnable application. Work is tracked by
[issue #1: project-planning](https://github.com/bryancastillo10/ao-mbr-forecast-platform/issues/1).
Database access, extraction, training, APIs, and UI have not been implemented or
validated here.

## Data-first development

```text
Source SQL Server (read only)
  -> connector + user-reviewed plant mapping
  -> versioned extracted dataset
  -> cleaning microservice + user-reviewed rules
  -> cleaned dataset + explicit database save
  -> ML training microservice + user-configured splits/models
  -> comparison, suggestions and manual selection
  -> selected-model predictions + explicit dataset save

Bilingual UI controls each task through backend orchestration.
```

The user configures a connection and reviews mappings once. The backend handles
subsequent connections, discovery, validation, and user-triggered extraction.
Plant-specific bindings belong in profiles. The first dataset interface preserves
existing workbook aliases and wide datetime tables from the prior pipeline;
AO-MBR concept mappings are carried in metadata.
Different database engines need adapters; different schemas need mappings.

M1 establishes a minimal development shell. M2 delivers the first functional
slice: a reproducible dataset from the local database. M3 validates one forecasting
workflow before expanding models and targets. M4–M7 add APIs, UI, integration, and
local deployment. See [ROADMAP.md](ROADMAP.md) for completion gates.

## MVP direction

- SQL Server connection profiles, schema discovery, plant profiles and mappings.
- Date-range extraction, unit normalization, quality reports, and data exploration.
- User-configured cleaning with supplied statistical rules and preprocessing;
  reviewed cleaned datasets can be saved into designated database tables.
- Reproducible training, chronological evaluation, and a persistence baseline.
- User-configured chronological splitting and model selection for training.
- Separate model recommendation, manual selection, prediction execution, and
  saving the selected model's prediction dataset.
- Saved execution history, dataset lineage, models, metrics, and diagnostic plots.
- English (`en`) and Traditional Chinese (`zh-TW`) UI with a static process diagram.
- Separate source database, application metadata, and local artifacts.

Cloud hosting, application authentication, additional database engines, live SCADA,
and autonomous equipment control are outside the initial MVP. Deployment assumes
a single trusted local user with loopback access.

## Documentation

| File | Purpose |
| --- | --- |
| [ROADMAP.md](ROADMAP.md) | M0–M7 deliverables, dependencies, completion evidence |
| [AGENTS.md](AGENTS.md) | Development instructions and reading order |
| [Requirements](docs/REQUIREMENTS.md) | MVP behavior and acceptance criteria |
| [Domain](docs/DOMAIN.md) | Process concepts, parameter identity, candidate targets |
| [Architecture](docs/ARCHITECTURE.md) | Component and storage boundaries |
| [Technology stack](docs/TECH_STACK.md) | Preferred stack, environment conventions and validation gates |
| [Data integration](docs/DATA_INTEGRATION.md) | Connections, discovery, mapping, extraction |
| [Data contract](docs/DATA_CONTRACT.md) | Profiles, observations, quality, dataset manifest |
| [ML pipeline](docs/ML_PIPELINE.md) | Leakage prevention, training, evaluation, inference |
| [Decisions](docs/DECISIONS.md) | Confirmed direction, proposals, unresolved questions |

Detailed API, UI, testing, and deployment specifications will be added when their
phases begin. Endpoint examples and technology proposals are not implemented contracts.

## Existing pipeline as reference

The sibling `ao-mbr-data-pipeline` repository contains prior extraction, cleaning,
workbook aliases, training, and forecasting workflows. Its tested data formats are
the first compatibility baseline, not a runtime dependency. It is not modified by
this planning work. Review its
filling rules, A1/A2 combinations, fault thresholds, and training assumptions before
reuse. Existing results do not validate the new platform.

## Development

Use short-lived branches named `[github-branch-number]-[project-phase]-[task-phrase]`
and PRs linked to task issues. Example: `1-m0-project-overview`.
Installation, startup, application checks, and CI
will be added and verified in M1. Keep credentials, actual plant datasets, generated
state, and model binaries out of version control.
