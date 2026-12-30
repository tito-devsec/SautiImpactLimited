# Browser client integration

This directory contains the design assets and types for the upcoming React and TypeScript PWA. There is no production web app here yet.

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
