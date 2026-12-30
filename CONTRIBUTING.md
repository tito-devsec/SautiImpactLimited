# Contributing

Read SECURITY.md first. Work from develop on a feature branch. Keep main for reviewed releases. Never push implementation changes directly to main. Use a short, specific commit subject and your verified account. Do not append co-author trailers.

Before a review, run the backend checks, update the OpenAPI contract and include migrations with schema changes. Prove that unrelated schools cannot access each other's records. Include rollback and offline behaviour where applicable. Use synthetic fixtures. Never attach production logs or student data.

Review changes to authentication, migrations, CI, contracts and safeguarding with a responsible maintainer. Merge only after checks pass. Release through a separate pull request from develop to main.
