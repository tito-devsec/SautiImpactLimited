# Browser client integration

The bilingual React public site and [account dashboards](../document/dashboard-access.md) live in website/. Run `npm ci --ignore-scripts` and `npm run dev:web` with the API on 127.0.0.1:8000. See the [website acceptance guide](../document/public-website.md) for deployment, accounts and manual tests. The existing school events client has a separate entry point.

- [Full company lockup](public/brand/company.svg), [wordmark](public/brand/sauti.svg), [white wordmark](public/brand/sauti-white.svg), [icon](public/brand/icon.svg)
- [API declarations](src/api.d.ts), [integration guide](../document/api.md), [endpoint index](../document/endpoints.md)
- Serve under the same origin as /api, or proxy /api to http://127.0.0.1:8000 on the development server. Never expose API secrets in Vite variables.

Use `import type {paths, components} from "./api"` from a file under src. A request type can be referenced as `components["schemas"]["Movement"]`. Use `components["schemas"]["Estimate"] | components["schemas"]["Review"]` and narrow on state before displaying days of cover.

Regenerate after backend changes from this directory using Node 22 or later.

```bash
npx --yes openapi-typescript@7.13.0 ../document/openapi.json -o src/api.d.ts
npx --yes -p typescript tsc --noEmit --strict --lib es2022,dom src/api.d.ts
```

Start with the public lesson pack, staff sign-in, organization selector and daily close. A student kiosk must run separately from privileged sessions. Keep staff credentials in memory only. Store only explicitly approved lesson packs and non-sensitive queued aggregates offline. Use the manual retry flow when background sync is unavailable.

## Offline client (implemented integration slice)

The reusable TypeScript client verifies signed packs using an independently pinned Ed25519 public key and IndexedDB, persists only explicit aggregate assessment fields, and reconciles acknowledgements by actor and organization. Service worker caches the static fallback shell only and signals an active signed-in client on supported Background Sync events. Manual sync remains available; no bearer is stored in the browser database or service worker. The /offline.html demonstration is for public lessons; it is not a full role-based React dashboard. Configure the deployed public key independently; do not bundle private keys.

Install locked dev tools with npm ci --ignore-scripts, run npm run generate, npm run build:offline and npm test. The offline shell is served by the production reverse proxy.

## Accessible Events web application

Run `npm ci --ignore-scripts` and `npm run dev`, then visit `/events/` on the development server. Vite proxies `/api` to port 8000. For Caddy production, run `npm run build:events` first; it creates `public/events/` without touching the offline reader. The generated production bundle is not tracked. See [accessible events](../document/accessible-events.md) for setup, role boundaries and manual verification.
