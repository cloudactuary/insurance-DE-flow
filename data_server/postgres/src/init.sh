#!/bin/bash


set -e

until pg_isready -h localhost -U "${PG_ADMIN}"; do
    sleep 1
done

cat /usr/local/bin/init.sql | psql -v ON_ERROR_STOP=1 --username "${POSTGRES_USER}" --dbname "${POSTGRES_DB}"


# psql -U pol -d pol