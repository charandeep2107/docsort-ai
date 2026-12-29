"""Small forward migrations for the embedded SQLite database."""

from alembic.migration import MigrationContext
from alembic.operations import Operations


def upgrade(conn):
    version = conn.exec_driver_sql("PRAGMA user_version").scalar()
    if version > 2:
        raise RuntimeError("Database belongs to a newer DocSort release")
    if version < 1:
        conn.exec_driver_sql(
            "CREATE VIRTUAL TABLE IF NOT EXISTS search USING fts5(body)"
        )
        conn.exec_driver_sql("PRAGMA user_version=1")
    if version < 2:
        op = Operations(MigrationContext.configure(conn))
        for table in ("semantic_index", "classifications", "document_metadata"):
            if not any(
                row[1] == "file_id"
                for row in conn.exec_driver_sql("PRAGMA table_info(" + table + ")")
            ):
                conn.exec_driver_sql(
                    "ALTER TABLE "
                    + table
                    + " ADD COLUMN file_id INTEGER REFERENCES files(id) ON DELETE CASCADE"
                )
                conn.exec_driver_sql(
                    "UPDATE "
                    + table
                    + " SET file_id=CAST(name AS INTEGER) WHERE CAST(name AS INTEGER) IN (SELECT id FROM files)"
                )
            op.create_index(
                "idx_" + table + "_file",
                table,
                ["file_id"],
                unique=True,
                if_not_exists=True,
            )
        conn.exec_driver_sql("PRAGMA user_version=2")
