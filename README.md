![Sauti Impact Limited](frontend/public/brand/company.svg)

# Sauti Impact

Sauti helps schools in Tanzania plan menstrual supplies, hear students' suggestions and coordinate accessible educational visits. This repository contains a backend for development with synthetic data. Real school participation, live SMS and public outcome reporting require separate approval. See [NEXT-SMS operations](document/messaging.md) for the consent workflow and delivery worker.

| Start here | Contents |
|---|---|
| [Backend](backend/README.md) | Python 3.12, FastAPI, PostgreSQL, local setup and tests |
| [Frontend](frontend/README.md) | React public site, verified partner portal, events client and offline library |
| [Website checks](document/public-website.md) | Pages, permissions, API connections and manual acceptance tests |
| [API contract](document/openapi.json) | OpenAPI 3.1 schema for every implemented operation |
| [API guide](document/api.md) · [Endpoint index](document/endpoints.md) | Permissions, examples, retries and frontend flows |
| [Implementation notes](document/implementation.md) | Fourteen phases, design choices, outstanding work and references |
| [Release checks](document/release.md) | Operational and child protection prerequisites |

## Run locally

Follow [the setup instructions](backend/README.md) to generate local configuration, start the database and run migrations. Open [Swagger UI](http://127.0.0.1:8000/docs) after starting the service. Use synthetic counts only.

## Development

Use feature branches and pull requests against develop. Release changes to main separately. Review [contributing](CONTRIBUTING.md), [repository controls](document/repository-security.md) and [security reporting](SECURITY.md). Keep personal information, production exports, tokens and environment files outside version control.

## License

Source code is offered under the [Apache License 2.0](LICENSE). The license does not grant rights to the Sauti name or marks. External content and models have their own terms.

## Finalization

[Production and operations guide](document/operations.md) · [Security assessment](document/security-assessment.md) · [Offline integration slice](frontend/README.md). The v0.3.0 release includes institutional notifications, reviewed media, a scheduler, candidate-model evaluation, a signed offline client, and operational/security checks. Live SMS/email, production deployment and real-learner pilots require explicit validation.
