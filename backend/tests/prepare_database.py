"""Prepare the restricted role on a disposable PostgreSQL test cluster."""

from app.db import engine, execute, one

if __name__ == "__main__":
    if not (engine().url.database or "").endswith("_test"):
        raise SystemExit("Refusing to prepare a non-test database")
    with engine().begin() as connection:
        if not one(connection, "SELECT 1 FROM pg_roles WHERE rolname='sauti_runtime'"):
            execute(connection, "CREATE ROLE sauti_runtime NOLOGIN NOSUPERUSER NOBYPASSRLS")
