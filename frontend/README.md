# Frontend

React, Vite and TypeScript frontend with a responsive workbench homepage.
The homepage supports English and Traditional Chinese, including localized
AO-MBR diagram assets. The Data page tests backend-configured database connections
and extracts single-parameter raw datasets. The separate Preparation page loads
a parameter catalog, extracts selected sensors for one range and assembles their
completed datasets. The completed dataset ID is selected for future cleaning.
Other workflow pages remain layout placeholders.

## WSL setup

Validated on Ubuntu 22.04 in WSL with Node 24.0.0 and Bun 1.4.5.
Use Bun and commit `bun.lock`; do not generate npm or Yarn lockfiles.

```bash
cd frontend
nvm install
nvm use
# Bun was installed at ~/.local/bin/bun in this environment.
export PATH="$HOME/.local/bin:$PATH"
bun install --frozen-lockfile
bun run dev
```

For a new environment without Bun, after selecting Node:

```bash
npm install --global --prefix "$HOME/.local" bun@1.4.5
export PATH="$HOME/.local/bin:$PATH"
```

The development and preview servers bind to `127.0.0.1`.

## Source structure

```text
src/
  assets/                      # English and Traditional Chinese process images
  components/
    layout/                    # App shell, header, sidebar, language switcher
    ui/                        # Shared button and card primitives
    workspace/                 # Shared placeholder for planned workspaces
  features/
    overview/
      pages/OverviewPage.tsx
      components/              # Workflow, diagram, next step, recent activity
    data/pages/DataPage.tsx
    preparation/pages/PreparationPage.tsx
    experiments/pages/ExperimentsPage.tsx
    predictions/pages/PredictionsPage.tsx
    history/pages/HistoryPage.tsx
  lib/
    api/client.ts              # Shared JSON transport and safe HTTP errors
    react-query/query-client.ts # Shared server-state cache and request defaults
    i18n/                      # i18next setup, locale normalization and catalogs
      locales/
    zustand/                   # Workspace and boolean theme stores
    utils.ts                   # Shared class-name helper
  App.tsx                      # Composes shell and selects the feature page
  main.tsx                     # Initializes global styles, i18n and React
```

Keep each feature's pages and feature-specific components together. Add local
hooks, types or helpers within a feature when needed. Promote components to
`components/` when they are shared across features or belong to the app shell.
Features can use shared components and `lib/`; shared components should not import
feature implementations.

`lib/` contains this application's dependency integration and configuration code;
installed third-party packages remain managed in `node_modules`. Shared Zustand
stores belong in `lib/zustand/`, and translation setup and catalogs belong in
`lib/i18n/`. Use direct imports rather than adding barrel files for every folder.

The images in `src/assets/` are copies of the diagrams in root `assets/`, bundled
by Vite. Update these copies when the source diagrams change.

The language initially follows the browser's `zh-TW` locale, otherwise English.
Language switching updates UI text, image, image description, document language
and page title together. Language and navigation choices are session-only;
navigation currently changes client state rather than creating browser routes.
The connection action opens the Data page. Enter a backend-configured profile ID
(for example, `demo-source`), or leave it blank for the default profile, then select
**Test connection**. The page sends `POST /api/v1/connections` and displays pending,
success or translated error feedback. Success confirms database access and a source
read at the time of the test, rather than a persistent browser database session.
Credentials stay on the backend. Editing the ID clears the result; tests run only
on submission and do not retry automatically. Configure profiles and start the
service using the [backend README](../backend/README.md).
After a successful connection test, enter a configured mapping ID and revision,
then load its parameter catalog. Choose one parameter and source-local start/end
datetimes for extraction.

Open **Preparation** in the sidebar for the separate raw-dataset selection form.
Enter a backend-configured connection profile ID, mapping ID and revision, then
load the parameter catalog. This page works independently of the Data page and
does not require a prior extraction or chart preview. It lists configured sensors
with checkboxes, aliases,
descriptions and documented units. Search filters the visible cards; **Select all
shown** adds the visible sensors without clearing hidden selections. **Clear
selection** resets the choices. The summary follows catalog order. Selection
resets when the connection, mapping or catalog changes, or the panel unmounts.
Choose up to 30 sensors and a common source-local start/end range, then select
**Create raw dataset**. Preparation extracts parameters sequentially in catalog
order, polling each accepted job with React Query before submitting the next.
After all extractions complete, it sends their ordered dataset IDs to
`POST /api/v1/raw-datasets` and polls the assembly job every second. Inputs stay
locked while the run is active. Polling errors pause checks and offer a status
retry without a new submission. Failed or interrupted steps offer an explicit
retry that retains completed parents and the original inputs; submission retries
may create new backend jobs, including when a prior POST response was lost.
Assembly errors never silently omit a selected parameter.

The session-only `usePreparationStore` holds pinned workflow inputs, parent/job
references and `selectedRawDatasetId`. Only a completed assembly result matching
the submitted parents/parameters sets this cleaning selection. Starting another
run, changing the preparation selection/source/range or clearing preparation
clears the selected ID. React Query owns job responses; full measurements, masks
and lineage remain in backend artifacts. The cleaning input summary displays the
completed ID; the cleaning API and execution are still planned.

Leaving Preparation pauses browser polling; accepted backend jobs and in-flight
submissions continue. Returning resumes the session's tracking, while selection
form fields reset on unmount. Reload recovery and persisted history are not
implemented. Clearing preparation discards tracking without cancelling backend
jobs; retain the displayed job ID for manual inspection.

Single-parameter extraction also remains on **Data**. There, choose start/end
datetimes using the Calendar/Popover picker and its 24-hour hour/minute
selectors, then select **Extract parameter**. The picker supports English and
Traditional Chinese, keyboard calendar navigation, Escape to close and focus
return to its trigger. Choose a date before changing time; new dates start at
00:00. Both exact endpoints are inclusive;
timestamps are sent with seconds fixed to `:00`, without timezone conversion. The panel uses
the connection ID returned by the test, including for the default profile.

The page polls the accepted job every second until completion, failure or
interruption. Polling errors pause checks and offer a status retry without
resubmitting extraction. Submissions never retry automatically. Inputs are locked
while submitting or waiting for an active job. Completion shows the immutable
dataset ID, source/mapping/parameter identity, row/NULL counts, coverage and bounded
preview. A responsive Recharts time-series line chart appears on completion,
using the same bounded preview. It shows source-local timestamps and parameter
units with hover details, breaks at source NULLs, and preserves irregular timestamp
spacing without filling absent rows or inferring cadence. Truncated results are
explicitly labeled as preview-only. All-NULL/empty previews show an empty state;
individual data rows are not listed. Hover over the line for point details. The chart library loads only
when a completed result is displayed.
NULLs remain distinct from zero. Decimal previews may be approximate;
exact artifacts and lineage stay on the backend. Downloads are not available
from the UI. Cleaning, training and predictions remain unconnected.

For the existing synthetic fixture, test `demo-source`, load `demo-sensors` revision
`1`, select `A1_Qin`, and extract `2026-04-01T00:00:00` through
`2026-04-01T00:10:00`. The default fixture returns 10 rows with one source NULL.
Configure the demo mapping on the backend using its README first.

Leaving Data or retesting the connection unmounts the panel and stops browser
polling; accepted backend jobs continue. Record the job ID to inspect it using the
backend API. Reload/navigation recovery and run history are not implemented.

## API fetching and server state

The shared transport and TanStack React Query foundation are implemented under
[issue #7](https://github.com/bryancastillo10/ao-mbr-forecast-platform/issues/7).
`main.tsx` installs one stable `QueryClientProvider`. The UI does not issue requests
until a feature consumes a query or mutation.

Copy `.env.example` to `.env.local` to configure `VITE_API_BASE_URL`. It is the
backend origin without `/api/v1`, defaulting to `http://127.0.0.1:8000`.
Vite environment values are public build-time configuration; never include
credentials. Restart Vite after changes. For direct cross-origin requests,
configure the backend's documented CORS allowlist for the frontend origin.

Feature API modules call `apiRequest(path, decode, options)` from
`src/lib/api/client.ts`. Paths include their prefix, such as `/api/v1/parameters`;
`/health` stays unversioned. The decoder validates unknown JSON before returning
a typed result. For endpoints returning 204, use a decoder accepting `undefined`.
Pass JSON bodies with `json` and forward React Query's `signal` for cancellation.
Native network and abort errors propagate; HTTP failures become `ApiError` with
`status` and a safe backend `code`. Malformed errors use `http_error`; invalid
success payloads use `invalid_response`. Translate error codes in feature UI
with an unknown-code fallback; do not display raw exception messages or bodies.
The client does not log, retain raw error bodies, send cookies, or retry requests.

`src/features/health/api/health.ts` provides a typed query-options example for the
existing backend contract. A future component can consume it with:

```tsx
import { useQuery } from '@tanstack/react-query'
import { healthQueryOptions } from '@/features/health/api/health'

const health = useQuery(healthQueryOptions()) // inside a component or hook
```

React Query owns server state; Zustand owns navigation, theme and local workflow
choices. Queries are fresh for 30 seconds, use the library's default in-memory
garbage collection, and do not refetch on window focus. Stale active queries still
refetch on mount/reconnect. Query and mutation retries are disabled; features can
opt into an appropriate read retry policy. Use `isPending` for initial loading,
`isFetching` for background refresh, and `isError` for failures. No cache persistence
is configured. Include every profile, dataset, filter and revision affecting a
request in its query key, and pass the provided signal. Avoid previous-selection
placeholder data unless explicitly labeled. After a successful mutation,
invalidate the affected query keys. Extraction catalog keys include the connection,
mapping and revision; job keys include the job ID. GET requests forward cancellation
signals. Terminal states stop polling; errors expose an explicit retry.

## Notifications

`App.tsx` mounts one shared `Toaster` across workspace navigation. Components use
the Zustand hook to send translated messages:

```tsx
import { useToast } from '@/lib/zustand/toast-store'

const notify = useToast((state) => state.notify)
// Call from an event or mutation callback, not during render.
const id = notify({
  key: 'connection.notificationSuccess',
  values: { profile: 'demo-source' },
}, 'success')
// Optional programmatic dismissal:
useToast.getState().dismiss(id)
```

Variants are `success`, `error`, and `info` (default). Use translation keys with
optional interpolation values and `fallbackKey`; messages follow language changes.
Never pass credentials, raw server responses, or exception messages to toasts.
The queue retains the latest five notifications. Success/info messages dismiss
after six seconds; hovering or focusing pauses dismissal and restarts the interval
on exit. Errors require dismissal. All notifications have a keyboard-accessible
close button and use a polite live region. Connection tests also keep their result
inline so it remains available after a toast closes. Notifications are session-only.

## Styling

Use Tailwind v4 utilities in components for layout, spacing, typography and
responsive states. `src/index.css` contains the Tailwind imports, palette,
semantic shadcn token mappings and shared base styles. There is no `App.css`.

The light and dark palettes are defined in `src/index.css`:

| Token | Light | Dark |
| --- | --- | --- |
| `text` / `foreground` | `#070d0d` | `#f2f8f8` |
| `background` | `#f5fafa` | `#050a0a` |
| `primary` | `#1b8b8d` | `#72e2e4` |
| `secondary` | `#9ad5d6` | `#296465` |
| `accent` | `#79cccd` | `#328586` |

Use semantic utilities such as `bg-background`, `bg-primary`, `bg-accent`,
`text-foreground` (or `text-text`) and `border-border`. Shared surfaces and muted
tones derive from the palette. Primary buttons use dark text for contrast.

`useThemeStore` in `src/lib/zustand/theme-store.ts` owns the `isDarkMode` boolean,
`setIsDarkMode(boolean)` and `toggleDarkMode()` actions. `App` synchronizes the
boolean to the `.dark` class on the document root. The translated header toggle
is icon-only, has a translated accessible label, and exposes its state with
`aria-pressed`. Theme colors and the sun/moon icon transition over 300ms;
transitions respect reduced-motion preferences. Tailwind `dark:` variants also
follow this class. The app starts in light mode; the selection stays active across
workspace and language changes, and resets on reload. No OS-theme detection or
browser-storage persistence is enabled.

## Commands

```bash
bun run build    # TypeScript checks and production build
bun run lint     # ESLint
bun run test     # Transport and server-state checks with Bun's test runner
bun run preview  # Serve the production build locally
bun run shadcn add button  # Add components when needed
```

## Installed stack

- React, React DOM, Vite and TypeScript.
- Tailwind CSS with its Vite plugin; shadcn CLI, `components.json`, theme tokens
  and the `cn` helper in `src/lib/utils.ts`. Imports support `@/` → `src/`.
- Local shadcn-style Calendar (React DayPicker) and Popover (Radix) components,
  adapted to the installed pinned dependencies and existing button API. The
  extraction picker uses a fixed calendar zone to preserve source-local dates;
  no source timezone is inferred and API timestamps contain no offset.
- Zustand, Recharts, Lucide React, i18next and react-i18next.
- TanStack React Query for server-state caching and asynchronous requests.

Versions are pinned in `package.json` and resolved in `bun.lock`.
The API foundation was checked with Node 24.0.0 and Bun 1.4.5: build, lint,
eight focused tests and frozen-lockfile installation passed. This host also has
an older Bun on the Node toolchain path; put `~/.local/bin` first in `PATH`.
The Preparation workflow has also been verified in the browser against the live
demo backend, including cross-origin catalog, extraction and assembly requests.
Zustand holds the active workspace; i18next/react-i18next own the language and
translation catalogs. React Query owns catalog and job responses; component state
holds Data-page job IDs and form choices. The preparation store holds session-only
workflow references and the completed raw dataset ID selected for cleaning.
Credentials never enter frontend state.

The raw-dataset handoff passes `bun run build`, `bun run lint` and all 38 tests.
Browser verification used `demo-source`, `demo-sensors` revision `1`, and
`A1_Qin`, `A1_COD_in`, `A1_A_DO` over the inclusive local range
`2026-04-01T00:00:00` through `2026-04-02T00:00:00`. Three extraction jobs and
one assembly completed with 1,378 rows. Backend logs confirmed two assembly
status polls and no further polling after completion. The cleaning-selected ID
survived workspace navigation, displayed in both languages and disappeared when
preparation was cleared. No console warnings or errors were observed. The
production build retains the existing bundle-size warning; failure/retry paths
were covered by automated tests rather than induced in this browser run.

shadcn uses generated component source rather than a prebuilt component bundle.
Its foundation was configured manually following the official installation guide:
https://ui.shadcn.com/docs/installation/manual
The registry initialization request failed with a self-signed certificate-chain
error in this environment, including with Node's system trust option. Future CLI
component downloads need the appropriate trusted CA configured; TLS validation
has not been disabled.
