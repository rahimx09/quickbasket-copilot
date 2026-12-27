"""Seed the supplied synthetic catalog through the direct database URL."""

from __future__ import annotations

from dotenv import load_dotenv
import psycopg
from psycopg.rows import dict_row

from copilot.persistence import get_migration_database_url, seed_catalog


def main() -> None:
    load_dotenv()
    database_url = get_migration_database_url()
    try:
        with psycopg.connect(
            database_url,
            row_factory=dict_row,
            prepare_threshold=None,
        ) as connection:
            seeded = seed_catalog(connection)
    except psycopg.Error:
        raise RuntimeError(
            "Catalog seeding failed; verify direct connection access, "
            "database permissions, and that migrations have run."
        ) from None

    print(
        "Catalog source records: "
        f"{seeded['orders']} orders, {seeded['products']} products, "
        f"{seeded['order_items']} order items."
    )


if __name__ == "__main__":
    main()
