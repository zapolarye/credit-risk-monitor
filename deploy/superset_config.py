"""Local-only demonstration config. No credentials are stored in this file."""
import os
SECRET_KEY=os.environ["SUPERSET_SECRET_KEY"]
SQLALCHEMY_DATABASE_URI="sqlite:////app/superset_home/superset.db"
PREVENT_UNSAFE_DB_CONNECTIONS=False  # allow only this local SQLite demo; do not use for production.
WTF_CSRF_ENABLED=True
FEATURE_FLAGS={"DASHBOARD_NATIVE_FILTERS":True}
