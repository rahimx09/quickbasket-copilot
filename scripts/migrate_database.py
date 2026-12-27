"""Apply schema and LangGraph checkpoint migrations to the direct database."""

from __future__ import annotations

from dotenv import load_dotenv
from langgraph.checkpoint.postgres import PostgresSaver
import psycopg
from psycopg.rows import dict_row

from copilot.persistence import apply_migrations, get_migration_database_url


def main() -> None:
    load_dotenv()
    database_url = get_migration_database_url()
    try:
        with psycopg.connect(
            database_url,
            row_factory=dict_row,
            prepare_threshold=None,
            autocommit=True,
        ) as connection:
            applied = apply_migrations(connection)
            PostgresSaver(connection).setup()
    except psycopg.Error:
        raise RuntimeError(
            "Database migration failed; verify direct connection access "
            "and database permissions."
        ) from None

    if applied:
        print(f"Applied migrations: {', '.join(applied)}")
    else:
        print("Application schema migrations are already current.")
    print("LangGraph checkpoint schema is ready.")


if __name__ == "__main__":
    main()
