#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -f .env ]; then
  umask 077
  python3 - <<'PY'
import secrets
from pathlib import Path
Path('.env').write_text('SUPERSET_SECRET_KEY='+secrets.token_urlsafe(48)+'\nSUPERSET_ADMIN_PASSWORD='+secrets.token_urlsafe(18)+'\n')
PY
fi
docker compose up -d
printf 'Superset initializes in the background. Open http://localhost:8089/superset/dashboard/credit-risk-monitor/ once healthy.\nUsername: admin\n'
grep '^SUPERSET_ADMIN_PASSWORD=' .env | cut -d= -f2 | sed 's/^/Password: /'
printf 'If not yet ready: docker compose logs -f superset\n'
