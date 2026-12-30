# Release and safeguarding checklist

## Before merging

- Check the branch diff for credentials, unwanted assets, student information, unexpected authors and generated files outside the declared API artifacts.
- Verify formatting, migrations up and down on a disposable database, permission tests, cross-school denial, concurrency, duplicate deliveries, revoked sessions, expired commands and the OpenAPI diff. Keep the migration owner separate from the runtime account.
- Check the current pull request status and [repository settings](repository-security.md). Resolve review feedback before merge. Production deployment is separate.

## Before involving learners or sending SMS

- Record school approval, controller responsibilities, privacy risk assessment, applicable registration and transfer requirements, permissions for each media asset and agreed deletion windows. Obtain appropriate guardian authorization and learner assent for children. Adults give their own consent.
- Update and verify learner enrollment and consent renewal before real child data is collected. The current 10–19 school-consent field does not establish guardian authorization for minors or separate adult consent for ages 18–19. Review the privacy and terms pages, controller roles, actual media permissions and applicable procedures with qualified local reviewers.
- Review the safeguarding plan with trained staff and an independent contact outside the school. Provide an accessible route if school staff are implicated. Display support information before participation. Disable the feature if trained coverage is unavailable.
- Test Kiswahili text, captions, sign-language content, audio privacy, screen readers, keyboard access and shared-device reset with qualified reviewers. Keep paper participation available. A school without accessible facilities needs practical support even if a knowledge quiz scores well.
- Use invented UUIDs throughout SMS simulation and an operator-owned test recipient in sandbox. Before enabling live NEXT-SMS, verify the recipient and relationship, assess shared phone risks, define quiet hours and costs, authenticate webhooks, prevent replays and test revocation against in-flight jobs. Never join telephone records to school answers.

## Deployment runbook

1. Build the reviewed revision. Scan the image and dependency lock set, verify licences and provision a private database with encrypted backups. Use managed secrets and private networking. Test restore and rotation before go-live.
2. Restrict ingress to TLS and the intended web origin. Configure request-size limits, rate limits, timeout budgets, protected documentation and no body or query logging. Reconcile the default development permissions against actual service roles.
3. Take a backup. Apply migrations once with the migration identity. Verify runtime grants, tenant policies, database connectivity and audit writes. Start the non-owner API, then check /health, /ready and /api/v1/public/impact. Monitor error rates, connection pressure, failed sign-ins, late closures and mismatched deliveries.
4. If checks fail, stop writes and outbound jobs. Restore a compatible image. Restore the backup into an isolated database if needed. Downgrade migrations only after validating loss and compatibility. Reconcile missing movements, pledges, withdrawals and revoked credentials before reopening.
5. Do not enable the messaging worker before the [provider checklist](messaging.md) is complete. Run app.maintenance daily through a restricted trusted scheduler. Record checks, owner, times and decision privately. Report incidents using [SECURITY.md](../SECURITY.md). Never publish personal evidence in GitHub issues.
