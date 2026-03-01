"""
Create the application database if it does not exist.
Connect to the default 'postgres' database to run CREATE DATABASE.
Safe to run every time (idempotent when DB already exists).
"""
import os
import sys

# Only run when using PostgreSQL
if os.environ.get("DB_ENGINE") != "django.db.backends.postgresql":
    sys.exit(0)

import psycopg2
from psycopg2 import sql
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

db_name = os.environ.get("DB_NAME", "webhook_receiver")
# Restrict to safe characters for database name
if not db_name.replace("_", "").isalnum():
    print(f"Invalid DB_NAME: {db_name}", file=sys.stderr)
    sys.exit(1)

conn = psycopg2.connect(
    host=os.environ.get("DB_HOST", "localhost"),
    port=os.environ.get("DB_PORT", "5432"),
    user=os.environ.get("DB_USER", ""),
    password=os.environ.get("DB_PASSWORD", ""),
    database="postgres",
)
conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
cur = conn.cursor()
cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db_name,))
if cur.fetchone() is None:
    cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(db_name)))
    print(f"Created database: {db_name}")
else:
    print(f"Database already exists: {db_name}")
cur.close()
conn.close()
