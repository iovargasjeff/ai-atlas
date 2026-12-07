#!/bin/sh
set -eu
umask 077
export PGUSER="$POSTGRES_USER" PGDATABASE="$POSTGRES_DB"
case "${1:-backup}" in
  backup)
    file="/backups/atlas-$(date -u +%Y%m%dT%H%M%SZ).dump"
    trap 'rm -f "$file.tmp"' EXIT
    pg_dump --format=custom --file="$file.tmp"
    pg_restore --list "$file.tmp" >/dev/null
    mv "$file.tmp" "$file"
    find /backups -maxdepth 1 -name 'atlas-*.dump' -mtime +13 -delete
    printf 'Backup verificado: %s\n' "$file"
    ;;
  verify)
    file="$(find /backups -maxdepth 1 -name 'atlas-*.dump' | sort | tail -n 1)"
    test -n "$file"
    scratch="atlas_restore_$$"
    createdb "$scratch"
    trap 'dropdb "$scratch"' EXIT
    pg_restore --exit-on-error --dbname="$scratch" "$file"
    count="$(psql -XAt --dbname="$scratch" -c 'SELECT count(*) FROM models')"
    test "$count" -gt 0
    printf 'Restauración verificada: %s modelos\n' "$count"
    ;;
  *) exit 2 ;;
esac
