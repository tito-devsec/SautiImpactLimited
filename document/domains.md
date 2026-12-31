# Sauti production domains

This is the configuration for one Sauti deployment. It does not establish registration, DNS, certificate issuance or live availability. Secure control of both domains before enabling the production host group.

## DNS records

Create these records in the two DNS zones. Replace the IP description with the public IPv4 address of the reverse proxy. Add an AAAA record at each apex only when the proxy also serves IPv6.

| Zone | Name | Type | Target | Purpose |
|---|---|---|---|---|
| sautiimpact.org | @ | A | Proxy IPv4 address | Primary website and same-origin API |
| sautiimpact.org | www | CNAME | sautiimpact.org. | Redirect to the primary website |
| sautiimpact.org | api | CNAME | sautiimpact.org. | Primary API |
| sautiimpact.co.tz | @ | A | Proxy IPv4 address | Redirect to the primary website |
| sautiimpact.co.tz | www | CNAME | sautiimpact.co.tz. | Redirect to the primary website |
| sautiimpact.co.tz | api | CNAME | sautiimpact.co.tz. | Tanzania API |

Caddy handles the website redirects with HTTP 308 and retains the path and query. Both API names serve requests directly, including POST and OPTIONS. They share the database, permissions, rate limits and request history. Do not send the same operation to both. No wildcard, separate dashboard or admin subdomain is required.

## API contract

| Target | URL |
|---|---|
| Website and Google authorized JavaScript origin | `https://sautiimpact.org` |
| Primary API base | `https://api.sautiimpact.org/api/v1` |
| Tanzania API base | `https://api.sautiimpact.co.tz/api/v1` |
| Primary NEXT-SMS delivery callback | `https://api.sautiimpact.org/api/v1/messaging/nextsms/callback` |
| Inbound reply gateway | `https://api.sautiimpact.org/api/v1/messaging/inbound/reply` |
| Inbound opt-out gateway | `https://api.sautiimpact.org/api/v1/messaging/inbound/opt-out` |

The [OpenAPI servers](openapi.json) are origins. The [paths](endpoints.md) already contain the version prefix. For example, the login URL is `https://api.sautiimpact.org/api/v1/auth/workspace-login`. Probes at `/health` and `/ready` and approved files under `/media/` sit outside the version prefix. Production API hosts serve no website or interactive docs. Configure a single callback with the provider after verifying its delivery and authentication settings. Keep gateway credentials private.

The web and offline clients continue to call relative URLs on the primary website. The first OpenAPI server is relative so local Swagger requests stay local. Select the primary or Tanzania server explicitly in a client. Production CORS permits the two HTTPS apex origins and bearer requests. The www names only redirect. Staging stays same-origin.

## Deployment check

1. Follow [operations](operations.md). Set `SAUTI_DOMAIN=sautiimpact.org` in the production environment. The proxy imports [the hostname group](../backend/ops/domains/sautiimpact.org/production.caddy) automatically. Use a different, owned hostname for staging. Keep ports 80 and 443 reachable on the proxy.
2. Once DNS and TLS are ready, check both API hosts. Each probe should return HTTP 200 and a JSON status of ok. An unauthenticated request to `/api/v1/auth/me` should return 401. Verify the three redirects retain the full path and query.
3. Set `SAUTI_BASE_URL=https://api.sautiimpact.org` for the deployment probe script. Monitor both API names independently.

```sh
for host in api.sautiimpact.org api.sautiimpact.co.tz; do
    curl --fail --show-error --silent "https://$host/health"
    curl --fail --show-error --silent "https://$host/ready"
done
for host in www.sautiimpact.org sautiimpact.co.tz www.sautiimpact.co.tz; do
    curl --head "https://$host/events?lang=sw"
done
```
