#!/usr/bin/env bash
# Sahana Eden container entrypoint:
#  1. wait for PostgreSQL
#  2. on first run, build schema + prepopulate the Logistics template, create admin
#  3. start the web2py server on :8000
set -euo pipefail
cd /opt/web2py

DB_HOST="${EDEN_DB_HOST:-db}"
DB_PORT="${EDEN_DB_PORT:-5432}"

echo "[entrypoint] Waiting for PostgreSQL ${DB_HOST}:${DB_PORT} ..."
until python -c "import socket; s=socket.socket(); s.settimeout(2); s.connect(('${DB_HOST}', ${DB_PORT})); s.close()" 2>/dev/null; do
  sleep 2
done
echo "[entrypoint] PostgreSQL reachable."

INIT_FLAG="/opt/web2py/applications/eden/databases/.eden_inited"
if [ ! -f "${INIT_FLAG}" ]; then
  echo "[entrypoint] First run — building schema + prepopulating 'Logistics' (can take several minutes)..."
  python web2py.py -S eden -M -R applications/eden/static/scripts/tools/noop.py
  echo "[entrypoint] Bootstrapping admin user..."
  python web2py.py -S eden -M -R applications/eden/private/create_admin.py \
    || echo "[entrypoint] WARNING: admin bootstrap failed — register in the UI and grant the ADMIN role."
  echo "[entrypoint] Seeding homepage guide..."
  python web2py.py -S eden -M -R applications/eden/private/seed_homepage.py \
    || echo "[entrypoint] WARNING: homepage seed failed."
  echo "[entrypoint] Seeding common supply items..."
  python web2py.py -S eden -M -R applications/eden/private/seed_items.py \
    || echo "[entrypoint] WARNING: items seed failed."
  mkdir -p "$(dirname "${INIT_FLAG}")"
  touch "${INIT_FLAG}"
  echo "[entrypoint] Initialization complete."
fi

echo "[entrypoint] Starting Sahana Eden on 0.0.0.0:8000"
exec python web2py.py --no_gui -a "${WEB2PY_ADMIN_PASSWORD:-recycle}" -i 0.0.0.0 -p 8000
