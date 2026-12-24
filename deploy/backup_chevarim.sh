#!/bin/bash
set -euo pipefail

DATE=$(date +%F_%H-%M)
BACKUP_DIR=/var/backups/chevarim
MEDIA_DIR=/var/www/chevarim/media
PROJECT_DIR=/var/www/chevarim/chevarim_uz

mkdir -p "$BACKUP_DIR"

if [ -f /etc/chevarim/chevarim.env ]; then
    set -a
    source /etc/chevarim/chevarim.env
    set +a
fi

if [ -n "${DATABASE_URL:-}" ]; then
    pg_dump "$DATABASE_URL" | gzip > "$BACKUP_DIR/db_${DATE}.sql.gz"
elif [ -f "$PROJECT_DIR/db.sqlite3" ]; then
    cp "$PROJECT_DIR/db.sqlite3" "$BACKUP_DIR/db_${DATE}.sqlite3"
    gzip -f "$BACKUP_DIR/db_${DATE}.sqlite3"
fi

if [ -d "$MEDIA_DIR" ]; then
    tar -czf "$BACKUP_DIR/media_${DATE}.tar.gz" -C "$(dirname "$MEDIA_DIR")" "$(basename "$MEDIA_DIR")"
fi

find "$BACKUP_DIR" -type f -mtime +7 -delete
echo "Backup completed: $DATE"
