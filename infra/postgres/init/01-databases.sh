#!/bin/bash
# Runs once on a fresh Postgres volume: extra databases next to the main one.
#   airflow          -> Airflow metadata (ADR 0002: same instance, separate database)
#   newstracker_test -> isolated database for `make test`, never mixed with real data
set -euo pipefail
for db in airflow newstracker_test; do
  psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-SQL
    SELECT 'CREATE DATABASE $db OWNER $POSTGRES_USER'
    WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '$db')\gexec
SQL
done
