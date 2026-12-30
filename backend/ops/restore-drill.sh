#!/usr/bin/env bash
# Never restore over the active database. Run against an isolated test stack with the GPG private key.
set -euo pipefail
umask 077
archive="${1:?supply encrypted backup path}"
target="${2:?supply disposable sauti_restore_ database name}"
[[ "$target" =~ ^sauti_restore_[a-z0-9_]{1,32}$ ]] || { echo "Refuse non-drill target" >&2; exit 2; }
: "${CONFIRM_ISOLATED_RESTORE:?set CONFIRM_ISOLATED_RESTORE=yes on isolated stack}"
[[ "$CONFIRM_ISOLATED_RESTORE" == yes ]]
sha256sum -c "$archive.sha256"
docker compose exec -T db createdb -U postgres "$target"
gpg --batch --decrypt "$archive" |
    docker compose exec -T db pg_restore -U postgres --exit-on-error --single-transaction --no-owner -d "$target"
docker compose exec -T db psql -U postgres -d "$target" -v ON_ERROR_STOP=1 -c "SELECT version_num FROM alembic_version; SELECT count(*) AS organizations FROM organization;"
echo "Restored disposable database; verify sampled protected data and runtime permissions before deleting it."
