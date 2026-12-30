# Repository controls

## Tracked in Git

The backend job uses read-only repository permissions, commit-pinned external actions, ephemeral PostgreSQL and a test-only database. It runs on feature pushes and pull requests. The checkout step drops Git credentials. No production secrets are required. Review dependency updates manually. CODEOWNERS routes review to tito-devsec. Enable Dependabot version updates on the default branch after release.

## Owner settings to verify

The ruleset file is an import candidate. Checking it into Git does not activate it. In repository Settings → Rules → Rulesets review existing policies, verify the check name on a pull request, import github-ruleset.json if appropriate, and confirm the targets on main and develop. The proposed rules block deletion and force pushes and require a pull request, resolved conversations and the verify check. A sole maintainer cannot approve their own changes. The initial reviewer count is zero. Set it to one and require code owner review when an independent reviewer joins.

In Settings → Code security check secret scanning with push protection, private vulnerability reporting, Dependabot alerts and security updates, and CodeQL default setup for Python. Confirm Actions uses read-only tokens and requires approval for untrusted fork workflows. Do not run untrusted pull request code with a write token. Confirm two-factor authentication and review account and app access periodically.

Check a test pull request after enabling the rules. Verify that a failing check prevents merging, direct pushes are restricted, no bypass role has been unintentionally granted and a release can still be made. Do not test secret protection with live credentials.

See [GitHub repository security](https://docs.github.com/en/code-security/getting-started/securing-your-repository), [rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets) and [Actions security](https://docs.github.com/en/actions/reference/security/secure-use).
