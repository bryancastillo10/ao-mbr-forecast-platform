# Development guidance

## Read before changing code

1. Read [README.md](README.md), [ROADMAP.md](ROADMAP.md), and the task issue.
2. Read [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md) and relevant specifications.
   For data work: DOMAIN, DATA_INTEGRATION, DATA_CONTRACT. For training: ML_PIPELINE.
3. Check [docs/DECISIONS.md](docs/DECISIONS.md) for proposals and unresolved items.
4. Inspect implementation and working-tree changes before editing.

Current scope is M0 documentation. Implement later phases when requested by the
user. A roadmap entry is not authorization to build the whole platform. User
instructions take precedence over this file.

## Engineering boundaries

- Follow [docs/TECH_STACK.md](docs/TECH_STACK.md): Python services use pyenv and
  Poetry; frontend uses React/Vite/TypeScript, shadcn/ui, Zustand, Recharts, Lucide
  and i18next/react-i18next.
  Pin validated dependencies and commit lockfiles; do not replace the selected
  toolchain without a task-specific reason and documented decision.
- Use backend orchestration with explicit cleaning and ML training microservices.
  Keep shared domain/data contracts separate from integration, computation and UI.
- Keep ML independent of SQL drivers, plant table names, HTTP and frontend code.
- Resolve source-specific names through versioned profiles. Preserve plant,
  section, process unit, parameter, measurement basis, and unit identity.
- Implement SQL Server first. Keep an adapter boundary without building unused engines.
- Use short-lived task branches named `[github-branch-number]-[project-phase]-[task-phrase]`.
  Use the associated GitHub issue number, a lowercase phase such as `m0`–`m7`,
  and a lowercase, hyphen-separated task phrase. Example: `1-m0-project-overview`.
  Avoid permanent milestone branches.
- Use the sibling pipeline's data formats as the first compatibility baseline:
  wide datetime/alias tables, inclusive local ranges and quality masks. Preserve
  these interfaces before generalizing; see DATA_INTEGRATION and DATA_CONTRACT.
  Do not modify the sibling repository unless in task scope.

## Data rules

- Treat original plant measurement tables as read only. Save user-reviewed cleaned
  and selected-model prediction datasets only to designated output tables through
  backend persistence; never overwrite raw measurements or control equipment.
- Implement cleaning rules when supplied by the user; version rules and preserve
  masks and lineage. Fit learned statistical transformations on training data only.
- Keep source access separate from application metadata and artifact storage.
- Do not silently infer units, timezone, process meaning, joins or missing required
  features from names. Record evidence and unresolved facts.
- Preserve raw values and quality flags. Version conversions, aggregation,
  duplicate resolution, and filling rules.
- Do not combine A1/A2 or B1/B2 measurements without a reviewed domain rule.
- Validate query identifiers against discovered schema and parameterize values.
  Do not accept arbitrary browser-supplied SQL.

## ML rules

- Use chronological splits, training-only fitted transformations, and features
  available at the forecast origin. Enforce target-time boundaries across splits.
- Keep observed, invalid, missing, and imputed values distinguishable.
- Compare models to persistence on the same evaluation timestamps.
- Tune and recommend using validation data; reserve test data for final evaluation.
- Record dataset/profile versions, features, targets, horizon, policies, seeds,
  split boundaries, dependency versions, metrics and artifact checksums.
- Keep recommended, user-selected and active models distinct.
- Never invent metrics or assume weights transfer between plants.

## UI and operation

- Support `en` and `zh-TW` with translation keys for user-facing text. Internal
  parameter identifiers and units remain stable across languages.
- Use a static, translated AO-MBR process diagram for the first overview.
- Keep credentials on the backend, out of frontend state, responses, logs, exports
  and version control.
- Bind to loopback by default. Broader exposure, authentication and cloud services
  require a separate scope decision.

## Verification and documentation

- Run checks appropriate to the change and report commands, results and limitations.
  No application test or startup commands exist at M0.
- For documentation, check local links, terminology and cross-file consistency.
- Once code exists, prioritize meaningful tests of mapping, timestamps, conversion,
  reproducible extraction and leakage prevention.
- Update contracts with implementation changes; distinguish proposals from facts.
- Resolve ordinary reversible choices within task scope. Do not add approval steps
  for routine work. Escalate domain unknowns that affect data meaning.
