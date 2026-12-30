#!/bin/sh
set -eu
if [ -n "${RUNTIME_PASSWORD_FILE:-}" ]; then
    RUNTIME_PASSWORD=$(cat "$RUNTIME_PASSWORD_FILE")
fi
: "${RUNTIME_PASSWORD:?set runtime password}"
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" --set=runtime_password="$RUNTIME_PASSWORD" <<'SQL'
CREATE ROLE sauti_runtime LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS PASSWORD :'runtime_password';
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO sauti_runtime;
SQL
