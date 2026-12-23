#!/bin/sh
set -eu
if [ ! -f /app/superset_home/.credit-risk-initialized ]; then
  superset db upgrade
  superset fab create-admin --username admin --firstname Portfolio --lastname User --email portfolio@example.invalid --password "$SUPERSET_ADMIN_PASSWORD"
  superset init
  superset import-dashboards -p /app/risk/outputs/credit_risk_dashboard_docker.zip -u admin
  touch /app/superset_home/.credit-risk-initialized
fi
exec superset run -h 0.0.0.0 -p 8088 --with-threads
