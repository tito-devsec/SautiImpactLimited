![Sauti Impact Limited](frontend/public/brand/company.svg)

# Sauti Impact

**An open-source AI platform empowering children with disabilities to access essential resources, exercise their rights, learn and influence decisions affecting their lives.**

Sauti Impact Limited is designed for **boys and girls aged 6–19 in Tanzania**, with focused support for girls facing menstrual health and gender-related barriers. Ages 6–9 participate through teachers and guardians; ages 10–19 through authorized school access. Schools identify institutional needs, verify them, and invite partners to commit the right resources at the right time. NGOs, companies, government and education stakeholders can coordinate support using scoped, current institutional data, without seeing children’s private records.

[Start Sauti, register a school or partner, and issue learner access](document/dashboard-access.md)

### Core programmes

- **Haki Yangu — Know your rights:** reviewed bilingual, age-filtered education and a retrieval-grounded rights navigator.
- **Sauti Yangu — Anonymous children’s participation:** school-issued anonymous feedback, response tracking and school-level trends.
- **Sauti Access — Support children with their needs:** verified school/community needs, allocation and delivery; includes Akiba ya Dada menstrual support, accessible events and early-years support.

### Frontier technology in the source code

| Capability | Implementation and reviewer evidence |
|---|---|
| Demand prediction | [Weighted baseline](backend/app/planning.py), [Ridge model evaluation](backend/app/model_eval.py), [pad forecasting API](backend/app/modules/forecast.py), [recurring resource demand evaluation](backend/app/modules/inclusion.py). Aggregate historical observations only; holdout MAE, bounded projection, no automatic promotion. |
| Anonymous participation intelligence | [Voice API and aggregate IsolationForest trends](backend/app/modules/voice.py). No child-level profiling; minimum history, suppressed sparse data, human review. |
| AI rights retrieval | [Local semantic encoder](backend/app/retrieval.py), [age-filtered search](backend/app/modules/learning.py), [rights evaluation](backend/app/rights_eval.py). Uses approved, current source-linked material; keyword fallback; optional hash-pinned multilingual embedding model, no generated legal advice. |
| Verified needs and reach | [Inclusive institutional API](backend/app/modules/inclusion.py), [allocation and delivery](backend/app/modules/partners.py). Current scoped quantities, idempotent commitments, independent approvals, reviewed public reach snapshots. |
| Inclusive access | [PWA offline library](frontend/src/offline.ts), reviewed audio/TSL media infrastructure, [NEXT-SMS operations](document/messaging.md). No sensitive child records stored for offline sync. |

See the [inclusive programme architecture and model validation plan](document/inclusive-programmes.md) for the detailed data flow, evaluation conditions, privacy thresholds, test instructions and remaining pilot gates. Sauti is a prototype for concept review and testing with synthetic records; no school, government, UNICEF or NGO partnership is asserted. Production use with children requires further consent, operational, content, model and safeguarding validation.

| Start here | Contents |
|---|---|
| [Backend](backend/README.md) | Python 3.12, FastAPI, PostgreSQL, local setup and tests |
| [Frontend](frontend/README.md) | React public site, adult dashboards and account-free learner activities, events client and offline library |
| [Website checks](document/public-website.md) | Pages, permissions, API connections and manual acceptance tests |
| [Production domains](document/domains.md) | DNS records, website aliases, both API origins and callback URLs |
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
