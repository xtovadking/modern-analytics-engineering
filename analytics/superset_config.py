import os
from urllib.parse import quote

SECRET_KEY = os.environ["SUPERSET_SECRET_KEY"]

password = quote(os.environ["EMAP_SUPERSET_PASSWORD"], safe="")

SQLALCHEMY_DATABASE_URI = (
    f"postgresql+psycopg2://emap_superset:{password}"
    "@127.0.0.1:5433/emap_superset"
)

WTF_CSRF_ENABLED = True
