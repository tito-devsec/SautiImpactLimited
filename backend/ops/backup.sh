#!/usr/bin/env bash
# Run from backend with Docker Compose already configured. GPG recipient must be a pinned public fingerprint.
set -euo pipefail
umask 077
: "${BACKUP_DIR:?set an off-host protected backup directory}"
: "${BACKUP_RECIPIENT:?set verified GPG recipient fingerprint}"
[[ "$BACKUP_RECIPIENT" =~ ^[A-Fa-f0-9]{40,64}$ ]] || { echo "Require full recipient fingerprint" >&2; exit 2; }
mkdir -p "$BACKUP_DIR"
target="$BACKUP_DIR/sauti-$(date -u +%Y%m%dT%H%M%SZ)-$$.pgdump.gpg"
tmp="$(mktemp "$BACKUP_DIR/.backup.XXXXXX")"
trap 'rm -f "$tmp"' EXIT
# No cleartext archive is written to disk. Pass deployment file via COMPOSE_FILE or -f externally.
docker compose exec -T db pg_dump -U postgres -d sauti -Fc --no-owner |
    gpg --batch --yes --trust-model always --encrypt --recipient "$BACKUP_RECIPIENT" --output "$tmp"
test -s "$tmp"
mv "$tmp" "$target"
sha256sum "$target" > "$target.sha256"
printf 'Encrypted backup created: %s\n' "$target"
