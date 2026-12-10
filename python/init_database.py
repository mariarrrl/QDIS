
import sqlite3
from pathlib import Path

# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# File paths
DB_PATH = BASE_DIR / "database" / "qdis.db"
SCHEMA_PATH = BASE_DIR / "database" / "schema.sql"


def initialize_database():

    conn = sqlite3.connect(DB_PATH)

    try:
        conn.execute("PRAGMA foreign_keys = ON")

        with open(SCHEMA_PATH, "r", encoding="utf-8") as file:
            schema = file.read()

        conn.executescript(schema)
        conn.commit()

        tables = conn.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            ORDER BY name
        """).fetchall()

        print("=" * 45)
        print("QDIS - Database Initialization")
        print("=" * 45)

        print("\nDatabase created successfully.")
        print(f"Location: {DB_PATH}")

        print("\nAvailable tables:")

        for table in tables:
            print(f" - {table[0]}")

        print(f"\nTotal tables: {len(tables)}")

    except sqlite3.Error as error:
        conn.rollback()
        print(f"Database error: {error}")
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    initialize_database()
