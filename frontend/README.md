# Frontend

React, Vite and TypeScript frontend. The existing Vite starter remains in place;
application workflows and translation catalogs are not implemented yet.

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
Libraries are available for implementation; no stores, charts or translated
application screens have been added by the dependency setup.

shadcn uses generated component source rather than a prebuilt component bundle.
Its foundation was configured manually following the official installation guide:
https://ui.shadcn.com/docs/installation/manual
The registry initialization request failed with a self-signed certificate-chain
error in this environment, including with Node's system trust option. Future CLI
component downloads need the appropriate trusted CA configured; TLS validation
has not been disabled.
