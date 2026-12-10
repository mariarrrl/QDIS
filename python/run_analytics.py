
import sqlite3
from pathlib import Path

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent

DB_PATH = BASE_DIR / "database" / "qdis.db"

ANALYTICS_DIR = BASE_DIR / "database" / "analytics"


def execute_analysis(sql_path):

    conn = sqlite3.connect(
        DB_PATH.as_uri() + "?mode=ro",
        uri=True
    )

    try:

        query = sql_path.read_text(encoding="utf-8")

        cursor = conn.execute(query)

        columns = [
            column[0]
            for column in cursor.description
        ]

        results = cursor.fetchall()

        print("\n" + "=" * 75)
        print(sql_path.stem.upper())
        print("=" * 75)

        print("\n" + " | ".join(columns))
        print("-" * 75)

        for row in results:
            print(" | ".join(map(str, row)))

        print(f"\nTotal result rows: {len(results)}")

    except sqlite3.Error as error:

        print(f"SQL Error: {error}")

    finally:

        conn.close()


def run_analytics():

    while True:

        sql_files = sorted(
            ANALYTICS_DIR.glob("*.sql")
        )

        if not sql_files:
            print("No SQL analysis files found.")
            return

        print("\n" + "=" * 55)
        print("QDIS - SQL ANALYTICS ENGINE")
        print("=" * 55)

        for index, file in enumerate(sql_files, start=1):

            name = file.stem.replace("_", " ").title()

            print(f"{index}. {name}")

        print("0. Exit")

        try:

            choice = int(
                input("\nSelect analysis: ")
            )

        except ValueError:

            print("Please enter a valid number.")
            continue

        if choice == 0:

            print("QDIS Analytics closed.")
            break

        if not 1 <= choice <= len(sql_files):

            print("Invalid selection.")
            continue

        execute_analysis(
            sql_files[choice - 1]
        )

        input("\nPress Enter to continue...")


if __name__ == "__main__":
    run_analytics()
