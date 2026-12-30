#!/usr/bin/env bash
set -euo pipefail
: "${SAUTI_BASE_URL:?set HTTPS origin}"
[[ "$SAUTI_BASE_URL" == https://* ]]
curl --fail --silent --show-error --max-time 10 "$SAUTI_BASE_URL/health"
curl --fail --silent --show-error --max-time 10 "$SAUTI_BASE_URL/ready"
docker compose exec -T scheduler python -m app.healthcheck scheduler
if [[ "${SMS_MODE:-disabled}" != disabled ]]; then
    docker compose exec -T sms-worker python -m app.healthcheck sms_worker
fi
: "${BACKUP_DIR:?set backup location}"
find "$BACKUP_DIR" -name 'sauti-*.pgdump.gpg' -type f -mtime -2 -size +0c -print -quit | grep -q .
echo "Deployment probes passed"
