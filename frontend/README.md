# Frontend

React, Vite and TypeScript frontend with a responsive workbench homepage.
The homepage supports English and Traditional Chinese, including localized
AO-MBR diagram assets. Workflow pages are explicit layout placeholders;
backend operations and connection forms are not connected yet.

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
The connection action opens the Data placeholder. No backend calls, actual
connection setup, data cleaning, training or predictions are implemented here.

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
bun run preview  # Serve the production build locally
bun run shadcn add button  # Add components when needed
```

## Installed stack

- React, React DOM, Vite and TypeScript.
- Tailwind CSS with its Vite plugin; shadcn CLI, `components.json`, theme tokens
  and the `cn` helper in `src/lib/utils.ts`. Imports support `@/` → `src/`.
- Zustand, Recharts, Lucide React, i18next and react-i18next.

Versions are pinned in `package.json` and resolved in `bun.lock`.
Zustand holds the active workspace; i18next/react-i18next own the language and
translation catalogs. No server records, credentials or job statuses are stored
in client state. Charts will be added when data workflows are implemented.

shadcn uses generated component source rather than a prebuilt component bundle.
Its foundation was configured manually following the official installation guide:
https://ui.shadcn.com/docs/installation/manual
The registry initialization request failed with a self-signed certificate-chain
error in this environment, including with Node's system trust option. Future CLI
component downloads need the appropriate trusted CA configured; TLS validation
has not been disabled.
