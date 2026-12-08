# Upstream data cleaning: review and service-layer guide

## Purpose and status

Establish a cleaning service for the procedures in the local reference file
`data cleaning principle for SSMS.docx`. The Word source is intentionally ignored
by Git; this guide records its reviewed principles for repository readers.
This is a documentation proposal, reviewed on 2026-12-08; the service and its
routes are not implemented. The supplied document establishes the upstream
cleaning principles. It does not yet settle every executable rule.

The user clarified that the sibling pipeline's cleaning happens **after** this
process. Keep two distinct stages and dataset identities:

```text
Read-only plant measurements
  -> immutable raw extraction and prior-history context
  -> Stage A: Word-document anomaly diagnosis and correction
  -> reviewable upstream-cleaned dataset, masks and report
  -> optional explicit save to a designated output table
  -> Stage B: sibling-style forecasting data preparation
  -> prepared dataset and compatibility masks
  -> chronological model training and evaluation
```

Stage A preserves individual sensor identities, including A1/A2. Stage B is a
separate, versioned preparation policy; it must not run implicitly inside Stage A.
An internal artifact handoff can avoid a database round trip. Exporting to the
existing sibling application requires the adapter checks below.

This guide supplements [ARCHITECTURE.md](ARCHITECTURE.md),
[DATA_INTEGRATION.md](DATA_INTEGRATION.md), [DATA_CONTRACT.md](DATA_CONTRACT.md),
[ML_PIPELINE.md](ML_PIPELINE.md) and [API_ENDPOINTS.md](API_ENDPOINTS.md).
Runtime and dependency choices remain governed by [TECH_STACK.md](TECH_STACK.md).

## Review of the supplied principles

The source has five numbered procedures. The table distinguishes its instructions
from details still needed for implementation. No per-parameter threshold table is
present in the supplied file, despite the text referring to ranges listed below.

| Procedure | Source instruction | Implementation detail still needed |
| --- | --- | --- |
| 1. Range and missing-value correction | Replace an out-of-range or missing reading with the previous-day raw mean. Allow plant-specific limits. Persistent missingness later uses imputation. | Per-sensor bounds and units; equality at bounds; duration before persistent missingness; sufficient previous-day coverage and fallback. |
| 2. Outlier correction | Test the output of Correction 1 against previous-day mean ± a selectable standard-deviation multiple; recommend 2, optionally 2.5. Replace an outlier with the nearer boundary. | Whether the same multiplier defines detection and replacement; treatment of zero/undefined deviation and unusable statistics. |
| 3. Sudden-change correction | When consecutive readings after Correction 2 differ by more than the specified previous-day deviation, replace the current reading with their average. | Absolute-difference test, multiplier, maximum time gap, and whether the predecessor is the preceding Correction-2 value or a recursively corrected value. |
| 4. Noise reduction | Average the current and previous four readings; window length is adjustable. Also offer hourly, daily, weekly and monthly moving averages. | Input series, incomplete-window policy, missing-value behavior, and exact time-window/calendar definitions. |
| 5. Persistent unchanged readings and imputation | Detect an unchanged Correction-3 value over one hour; impute until readings change. Recommend RF for single-sensor autoregression; discuss RF, LSTM, SVR and KNN. | Flatline tolerance, elapsed-time coverage, trigger boundary, recovery signal, lag features, fitting/evaluation policy and recursive prediction limit. |

All means and deviations are described as calculated from **original raw data**,
not earlier corrected or imputed results. The embedded equation uses population
standard deviation: `sigma = sqrt(sum((x_i - mu)^2) / N)`. Record this explicitly;
a sample-standard-deviation library default would change the rule.

The source reports R² around 0.97 for RF/LSTM and suggests R² ≥ 0.85. Treat these
as source-reported results and an acceptance candidate, not validated performance
for this plant. No evaluation data, split or reproducible experiment accompanies
the file. The normal-distribution coverage percentages are explanatory context,
not guaranteed anomaly rates in plant data. A flagged change can be a real process
event; retain the raw reading and describe flags as rule findings.

### Rule ordering

Corrections 1 → 2 → 3 have explicit dependencies. Procedure 5 explicitly inspects
Correction 3, even though smoothing is numbered 4. The proposed execution graph is:

```text
Original raw history -> previous-day statistics ------------------+
                                                                |
Current raw readings -> C1 range/missing -> C2 outlier -> C3 step -+
                                                        |
                             +--------------------------+----------------+
                             |                                           |
                    unchanged/missing detection                    C4 smoothing
                             |                                  (separate view)
                    C5 imputation where eligible
                             |
                    corrected output plus masks
```

Preserve a separate smoothed view initially. Whether smoothing should instead
follow imputation and become the main exported value is an open domain choice.
Do not detect flatlines on the smoothed view. Keep C1 fills identifiable because
repeated previous-day means or clipping can manufacture flatlines. Likewise,
recovery should not be inferred from an imputed prediction changing.

## Proposed rule configuration

Use a backend-controlled, versioned rule profile tied to the reviewed plant
mapping. Resolve each rule by stable sensor alias, unit, measurement basis and
process identity. An unmapped sensor or unknown required unit is a configuration
finding, not an invitation to infer a bound from its name.

| Configuration group | Required semantics |
| --- | --- |
| History | Meaning of previous day (calendar day or trailing 24 hours), plant timezone evidence, raw dataset/context references, minimum count and coverage, null/invalid-value inclusion policy. |
| Range | Per-sensor lower/upper bounds, inclusive/exclusive comparisons, enabled rules, warning limits separate from correction limits if needed. |
| Outlier | Detection and replacement multipliers, population deviation, degenerate-statistics policy. |
| Step | Deviation multiplier, predecessor series, gap policy, current-point replacement policy. |
| Smoothing | Enabled output view, point/time window, minimum observations, missing handling and calendar conventions. |
| Missing/flatline | Explicit missing-signal detector, unchanged-value tolerance, one-hour elapsed duration semantics, source series, recovery and backdating policy. |
| Imputation | Algorithm/artifact revision, sensor lags, seed, maximum gap, permitted inputs, fit interval/split reference, fallback and validation criteria. |
| Output | Selected corrected/smoothed view, unresolved-cell behavior, forecasting eligibility and report policy. |

**Proposed safe behavior:** when required statistics or a fitted imputer are
unavailable, preserve the raw evidence, leave the affected output unresolved and
report the reason. Do not silently use the current day's full mean, the next
valid reading, zero, or a different filling algorithm. A policy can allow a
partial review artifact; it must report unresolved counts and eligibility.

Range checks use the raw current reading; later corrections use their designated
stage inputs. Compute history statistics once from the pinned raw history for
each applicable interval. Record included/excluded counts. Whether finite but
out-of-range raw history participates must be settled explicitly: excluding it
would qualify the source's instruction to use original raw data.

Extract context before the requested output start for previous-day statistics,
lag features, moving windows and flatline state. The integration service owns
these reads. Preserve inclusive local output ranges and record the larger context
range separately. No rule may read beyond the time permitted by its eligibility
policy. Reject unresolved timestamp/duplicate semantics instead of averaging
duplicate readings implicitly.

## Service responsibilities and use case

Follow the existing backend's handler → service → repository pattern. Establish
Stage A inside the explicit cleaning microservice boundary; a new independently
deployed service for every rule is unnecessary.

| Component | Responsibility |
| --- | --- |
| Backend cleaning handler | Validate the request shape, invoke the use case and return typed job references. Shared handlers map stable errors. |
| Backend cleaning service | Resolve immutable dataset/mapping/rule revisions, validate stage and context, record a job and dispatch a pinned cleaning request. No FastAPI imports or numerical cleaning in this layer. |
| Repository and job interfaces | Read rule/dataset metadata, submit execution, store job state and publish artifact references. Hide concrete storage and transport. |
| Cleaning worker/service | Validate data, compute raw-history statistics, apply rules, preserve masks, create review reports and publish complete outputs. No plant SQL or database credentials. |
| Pure cleaning core | Ordered transformations on typed sensor series, explicit history/state and rule configuration. Return values, findings and provenance; no HTTP or external I/O. |
| Integration and persistence | Extract approved source/context ranges; separately save a user-reviewed dataset to a designated destination. |
| ML service | Fit and validate learned imputers within chronological splits; provide pinned artifacts for application where allowed. Keep reusable estimators independent of SQL and HTTP. |

Suggested backend feature files are `features/cleaning/{handler,schemas,service,
interfaces,repo,errors}.py`, following the connection feature's conventions.
The cleaning service owns a separate Poetry project and numerical dependencies.
Select transport, job execution and artifact storage through the existing stack
decision process; this guide does not introduce a queue or new framework.

The orchestration use case should:

1. Resolve the requested raw dataset and rule revision; verify checksums, mapping,
   aliases, units, timestamps, input stage and history coverage.
2. Validate all required semantic settings. Return actionable findings before
   scheduling a run with ambiguous rules. Do not repeat Stage A on its own output.
3. Pin the execution configuration, code version and context; create a job through
   the chosen job adapter and return the existing asynchronous job contract.
4. Execute the correction graph, retaining raw/stage inputs and ordered findings.
5. Validate output alignment, counts and checksums; publish the artifact bundle
   together and only then expose a completed result. Failed/interrupted runs must
   not appear complete. A retry must not mutate an earlier dataset version.
6. Return a bounded preview, per-rule report and eligibility. Saving remains a
   separate user-triggered persistence use case.

### API alignment

Keep the planned `POST /api/v1/cleaning-runs` and `GET /api/v1/jobs/{job_id}`
from [API_ENDPOINTS.md](API_ENDPOINTS.md). The proposed first-stage request is:

```json
{
  "dataset_id": "raw-dataset-example",
  "cleaning_rule_revision": "upstream-rules-example-v1"
}
```

These are illustrative identifiers and proposed fields. The resolved rule profile
identifies Stage A; no browser-supplied SQL, filesystem paths, model binaries or
credentials are accepted. Dataset metadata resolves context and optional imputer
artifacts. A future Stage B request needs a distinct stage/profile contract.

Acceptance returns `202` with `job_id` and status URL. Completion exposes the new
dataset ID, stage, report/mask references, bounded preview, unresolved counts and
forecasting eligibility. Retain `completed`, `failed` and `interrupted` terminal
states. Use the existing `{"error":{"code":"..."}}` envelope; proposed domain
codes include `cleaning_rule_incomplete`, `cleaning_context_insufficient` and
`cleaning_input_stage_invalid`. Register their HTTP mappings during implementation.
Field details need an explicit schema/redaction decision before extending the
current error envelope. Translate UI messages through `en`/`zh-TW` keys.

## Output, provenance and downstream compatibility

Stage A produces a wide `datetime` dataset with separate original sensor aliases,
numeric values and explicit missing values. Keep raw observations immutable.
The proposed bundle also contains:

- A manifest with stage, parent/context dataset IDs and checksums, mapping/rule
  revisions, local time semantics, requested/context ranges, units, code and
  dependency versions, seed and any model/fit references.
- Aligned per-cell masks for raw missingness, range violations, previous-day
  replacement, outliers/clipping, steps/averaging, flatlines, RF imputation,
  smoothing and unresolved output. Flags can overlap and survive later changes.
- Ordered change records identifying timestamp, sensor, rule revision, stage
  input/output, reason and statistics/model reference. Retain the distinction
  between an anomaly finding, an attempted repair and a successful replacement.
- Per-sensor and per-rule counts, overlap/unique affected counts, coverage,
  before/after summaries and excluded/unresolved reasons. Do not add overlapping
  rule counts to claim a unique changed-cell count.
- Separate raw, corrected and optional smoothed previews, and explicit eligibility
  reasons. Persist large evidence in controlled artifacts rather than API payloads.

The reviewed sibling files are
[cleaning.py](../../ao-mbr-data-pipeline/src/cleaning.py),
[cleaning_policy.py](../../ao-mbr-data-pipeline/src/cleaning_policy.py),
[prepared_data.py](../../ao-mbr-data-pipeline/src/prepared_data.py),
[training/source.py](../../ao-mbr-data-pipeline/src/training/source.py) and
[etl/csv_loader.py](../../ao-mbr-data-pipeline/src/etl/csv_loader.py).
Their current behavior is a compatibility reference, not automatic authorization
to adopt each transformation in the new platform.

| Stage B behavior observed in the sibling | Handoff implication |
| --- | --- |
| Reads a wide `datetime` SQL table, default `dbo.CleanedSensorData`; requires unique local, timezone-naive, minute-aligned timestamps. | Confirm the destination schema and cadence. Do not silently resample Stage A data. |
| Resolves aliases and consolidates eight A1/A2 tank-sensor pairs with row means. | Preserve pairs through Stage A. Require a reviewed combination policy for Stage B. |
| Reindexes to minutes, forward-fills up to 10 minutes, removes synchronized freezes, masks flatlines/physical bounds and repairs short physical errors with time interpolation. | Version separately; these are different rules from the Word document. Review their interaction with upstream corrections. |
| Excludes specified sensors when constant. | Report feature removal; do not silently inherit it as a Stage A rule. |
| Exports `data_filled.csv` and the four masks named in DATA_CONTRACT. | Produce this bundle at the Stage B boundary while retaining Stage A evidence separately. |
| CSV importer expects full source-tag headers, then maps them to aliases. | An alias-based Stage A export is not directly accepted by that CSV importer. Use a reviewed tag adapter or backend persistence. |

Crucially, the sibling loader defines observed values by removing cells identified
by its own four masks. Passing Stage A replacements as ordinary values would
incorrectly make them appear observed. Before ML use, introduce an adapter that
propagates upstream quality through Stage B, including consolidation dependencies,
and excludes synthetic targets from observed-ground-truth evaluation. Preserve
rule-specific evidence; do not relabel all upstream corrections as forward fills.
The untouched sibling loader has no such upstream-quality contract today.

Keep the three cell-mask CSVs aligned exactly to prepared rows/columns. Preserve
the synchronized-corrupt mask's wider timestamp range for removed rows. Upstream
masks are additional evidence and must not change these existing alignment rules.

## Forecasting eligibility and learned imputation

A reproducible correction is not automatically eligible for forecasting. Record
the latest information time used by every output and the earliest time a finding
could have been known. One-hour flatlines cannot be known at their onset; marking
or repairing the entire preceding hour after the trigger is retrospective.
Offer that as an exploration policy, not as an origin-time available feature.

Previous-day means are historical references, not corrected-data averages. For
forecasting, establish whether they are a permitted causal online calculation or
a fitted statistical transformation. This is unresolved. Any learned thresholds,
imputers or other fitted statistics must use training data only; do not fit on the
entire extracted range before splitting. Record fit/apply boundaries for every
fold. An online policy must declare its allowed history and demonstrate that it
uses no information later than each forecast origin.

Fit RF imputation on observed, eligible training targets with lagged inputs.
Validate on chronologically later held-out gaps resembling the intended missing
durations; record R², RMSE, MAE, counts, coverage and a persistence comparison.
Select/tune using validation; reserve test for final evaluation. Imputed values
cannot serve as observed truth. Specify whether recursive estimates may enter
future lags, track their lineage and cap unsupported extrapolation.

Stage B also needs a leakage review: its time interpolation uses later endpoints,
and its whole-window run-length/freeze decisions can identify earlier readings
using later information. Stage A cannot make that downstream bundle forecasting
eligible by itself. Require an origin-safe policy or mark the result for
retrospective exploration until those dependencies are addressed.

## Decisions and acceptance checks before implementation

Resolve domain choices in a rule-profile review, starting with per-sensor limits,
previous-day definition/coverage, equality behavior, step predecessor, missing and
flatline triggers/recovery, smoothing placement and RF training/fallback policy.
Then settle the Stage B combination policy, propagated quality and actual database
handoff schema. These unknowns do not prevent service scaffolding, but affected
rules must not execute with invented defaults.

Implement meaningful checks alongside the service:

1. Boundary/equality cases, previous-day selection across midnight, population
   deviation, insufficient history and constant-history behavior.
2. Correction ordering with hand-calculated expected values; raw statistics must
   remain unchanged when prior corrections change.
3. Irregular timestamps, duplicate rejection, inclusive range/context separation,
   incomplete moving windows and unchanged readings across gaps/chunks.
4. One-hour trigger/recovery, correction-created plateaus, missing signals,
   unavailable imputer and maximum recursive gap.
5. Raw immutability, overlapping masks, quality propagation, observed-target
   exclusion, complete publication, retry/interruption and artifact reload.
6. Chronological imputer fitting and origin-time availability. Changing future
   data must not change earlier forecasting-eligible output.
7. Stage A → Stage B schema/alias/unit/mask parity, forbidden implicit section
   combinations, and a bounded real-database handoff on the deployment host.

The current review inspected document text and both embedded images, including
the standard-deviation equation. No cleaning computation, live SQL access,
imputation experiment or service runtime was validated. ROADMAP.md and
docs/DECISIONS.md are absent from this checkout; open choices are recorded here.
