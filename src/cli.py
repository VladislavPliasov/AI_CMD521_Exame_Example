"""CLI and menu system for Starwars DB Importer."""

from __future__ import annotations

import logging
import sys
from datetime import datetime
from pathlib import Path

from .db import get_connection, database_exists, create_database, create_schema, fetch_rows, table_exists, DB_NAME, DB_IP, DB_PORT, DB_USER
from .importer import import_all, import_one
from .utils import print_rows

ROOT = Path(__file__).resolve().parent.parent
LOG_DIR = ROOT / "logs"
BACKUP_DIR = ROOT / "backups"
LOG_DIR.mkdir(exist_ok=True)
BACKUP_DIR.mkdir(exist_ok=True)

LOG_FILE = LOG_DIR / f"{datetime.now():%Y-%m-%d}_starwars_importer.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(LOG_FILE, encoding="utf-8"), logging.StreamHandler()],
)
log = logging.getLogger("starwars")


def ensure_ready_for_import() -> bool:
    """Check if database exists and is ready for import."""
    if not database_exists(DB_NAME):
        print(f"  Database [{DB_NAME}] does not exist. Run option 1 first.")
        return False
    return True


def show_resource(resource: str, table: str, base_columns: list[str],
                  name_col: str = "name") -> None:
    """Show data from a resource table."""
    if not database_exists(DB_NAME):
        print(f"  Database [{DB_NAME}] does not exist. Run option 1 first.")
        return
    conn = get_connection(DB_NAME)
    try:
        if not table_exists(conn, table):
            print(f"  Table {table} does not exist. Run option 1 first.")
            return
        limit_in = input(f"  Limit (default 25, max 1000): ").strip() or "25"
        try:
            limit = max(1, min(1000, int(limit_in)))
        except ValueError:
            limit = 25
        filter_in = input(f"  Filter {name_col} LIKE (default none): ").strip()
        cols_csv = ",".join(base_columns)
        sql = f"SELECT TOP {limit} {cols_csv} FROM {table}"
        params: tuple = ()
        if filter_in:
            sql += f" WHERE {name_col} LIKE %s"
            params = (f"%{filter_in}%",)
        sql += f" ORDER BY id"
        headers, rows = fetch_rows(conn, sql, params)
        print_rows(headers, rows)
        print(f"  Showing {len(rows)} row(s)")
    finally:
        conn.close()


def show_people() -> None:
    """Show people data."""
    show_resource("people", "sw_people",
                  ["id", "name", "height", "mass", "gender", "homeworld_id"])


def show_films() -> None:
    """Show films data."""
    show_resource("films", "sw_films",
                  ["id", "title", "episode_id", "director", "release_date"])


def show_planets() -> None:
    """Show planets data."""
    show_resource("planets", "sw_planets",
                  ["id", "name", "climate", "population", "diameter"])


def show_species() -> None:
    """Show species data."""
    show_resource("species", "sw_species",
                  ["id", "name", "classification", "language", "homeworld_id"])


def show_vehicles() -> None:
    """Show vehicles data."""
    show_resource("vehicles", "sw_vehicles",
                  ["id", "name", "model", "manufacturer", "vehicle_class"])


def show_starships() -> None:
    """Show starships data."""
    show_resource("starships", "sw_starships",
                  ["id", "name", "model", "starship_class", "hyperdrive_rating"])


SHOW_HANDLERS = {
    "people": show_people,
    "films": show_films,
    "planets": show_planets,
    "species": show_species,
    "vehicles": show_vehicles,
    "starships": show_starships,
}


def show_statistics() -> None:
    """Show row counts for all tables."""
    if not database_exists(DB_NAME):
        print(f"  Database [{DB_NAME}] does not exist. Run option 1 first.")
        return
    conn = get_connection(DB_NAME)
    try:
        cur = conn.cursor()
        tables = [
            "sw_planets", "sw_films", "sw_people", "sw_species",
            "sw_vehicles", "sw_starships",
            "sw_film_characters", "sw_film_planets", "sw_film_starships",
            "sw_film_vehicles", "sw_film_species",
            "sw_person_species", "sw_person_vehicles", "sw_person_starships",
            "sw_planet_residents",
        ]
        print("  Table                          Rows")
        print("  ------------------------------  -----")
        for t in tables:
            cur.execute(
                "SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = %s",
                (t,),
            )
            if not cur.fetchone()[0]:
                print(f"  {t:<30}  (missing)")
                continue
            cur.execute(f"SELECT COUNT(*) FROM {t}")
            n = cur.fetchone()[0]
            print(f"  {t:<30}  {n}")
    finally:
        conn.close()


def backup_database() -> None:
    """Create a SQL dump backup of the database."""
    if not database_exists(DB_NAME):
        print(f"  Database [{DB_NAME}] does not exist.")
        return
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    bk_path = BACKUP_DIR / f"Starwars_{ts}.sql"
    conn = get_connection(DB_NAME)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES "
            "WHERE TABLE_SCHEMA='dbo' AND TABLE_NAME LIKE 'sw_%'"
        )
        existing = {r[0] for r in cur.fetchall()}
        order = [
            "sw_planets", "sw_films", "sw_people", "sw_species",
            "sw_vehicles", "sw_starships",
            "sw_film_characters", "sw_film_planets", "sw_film_species",
            "sw_film_starships", "sw_film_vehicles",
            "sw_person_species", "sw_person_starships", "sw_person_vehicles",
            "sw_planet_residents",
        ]
        tables = [t for t in order if t in existing]
        log.info("Starting SQL dump of %d tables to %s", len(tables), bk_path)
        with open(bk_path, "w", encoding="utf-8") as f:
            f.write(f"-- Starwars database backup\n")
            f.write(f"-- Generated: {datetime.now().isoformat()}\n")
            f.write(f"-- Database: {DB_NAME}\n")
            f.write(f"-- Server: {DB_IP}:{DB_PORT}\n")
            f.write(f"-- Restore order: parents first, junctions last\n\n")
            f.write(f"USE [{DB_NAME}];\n\n")
            f.write("SET QUOTED_IDENTIFIER ON;\n")
            f.write("SET NOCOUNT ON;\n\n")
            f.write("ALTER TABLE sw_film_characters NOCHECK CONSTRAINT ALL;\n")
            f.write("ALTER TABLE sw_film_planets NOCHECK CONSTRAINT ALL;\n")
            f.write("ALTER TABLE sw_film_species NOCHECK CONSTRAINT ALL;\n")
            f.write("ALTER TABLE sw_film_starships NOCHECK CONSTRAINT ALL;\n")
            f.write("ALTER TABLE sw_film_vehicles NOCHECK CONSTRAINT ALL;\n")
            f.write("ALTER TABLE sw_person_species NOCHECK CONSTRAINT ALL;\n")
            f.write("ALTER TABLE sw_person_starships NOCHECK CONSTRAINT ALL;\n")
            f.write("ALTER TABLE sw_person_vehicles NOCHECK CONSTRAINT ALL;\n")
            f.write("ALTER TABLE sw_planet_residents NOCHECK CONSTRAINT ALL;\n\n")
            total_rows = 0
            for t in tables:
                cur.execute(f"SELECT * FROM {t}")
                if not cur.description:
                    f.write(f"-- {t}: empty\n\n")
                    continue
                cols = [c[0] for c in cur.description]
                f.write(f"PRINT 'Loading {t}...';\n")
                f.write(f"IF OBJECT_ID('{t}','U') IS NOT NULL DELETE FROM {t};\n")
                rows = cur.fetchall()
                if not rows:
                    f.write(f"-- {t}: 0 rows\n\n")
                    continue
                batch = []
                for row in rows:
                    vals = []
                    for v in row:
                        if v is None:
                            vals.append("NULL")
                        elif isinstance(v, (int, float)):
                            vals.append(str(v))
                        elif isinstance(v, bytes):
                            vals.append(f"0x{v.hex()}")
                        else:
                            s = str(v).replace("'", "''")
                            vals.append(f"N'{s}'")
                    batch.append(f"({','.join(vals)})")
                    if len(batch) >= 500:
                        f.write(f"INSERT INTO {t} ({','.join(cols)}) VALUES\n")
                        f.write(",\n".join(batch) + ";\n")
                        batch = []
                if batch:
                    f.write(f"INSERT INTO {t} ({','.join(cols)}) VALUES\n")
                    f.write(",\n".join(batch) + ";\n")
                f.write(f"-- {t}: {len(rows)} rows\n\n")
                total_rows += len(rows)
            f.write("ALTER TABLE sw_film_characters WITH CHECK CHECK CONSTRAINT ALL;\n")
            f.write("ALTER TABLE sw_film_planets WITH CHECK CHECK CONSTRAINT ALL;\n")
            f.write("ALTER TABLE sw_film_species WITH CHECK CHECK CONSTRAINT ALL;\n")
            f.write("ALTER TABLE sw_film_starships WITH CHECK CHECK CONSTRAINT ALL;\n")
            f.write("ALTER TABLE sw_film_vehicles WITH CHECK CHECK CONSTRAINT ALL;\n")
            f.write("ALTER TABLE sw_person_species WITH CHECK CHECK CONSTRAINT ALL;\n")
            f.write("ALTER TABLE sw_person_starships WITH CHECK CHECK CONSTRAINT ALL;\n")
            f.write("ALTER TABLE sw_person_vehicles WITH CHECK CHECK CONSTRAINT ALL;\n")
            f.write("ALTER TABLE sw_planet_residents WITH CHECK CHECK CONSTRAINT ALL;\n")
            f.write(f"\nPRINT 'Restore complete: {total_rows} rows in {len(tables)} tables';\n")
        size_kb = bk_path.stat().st_size / 1024
        log.info("Backup written: %s (%.1f KB, %d tables, %d rows)",
                 bk_path, size_kb, len(tables), total_rows)
        print(f"  Backup file: {bk_path} ({size_kb:.1f} KB, {total_rows} rows)")
    except Exception as e:
        log.error("Backup failed: %s", e)
        print(f"  Backup failed: {e}")
    finally:
        conn.close()


def truncate_all() -> None:
    """Truncate all tables in reverse order."""
    if not database_exists(DB_NAME):
        print(f"  Database [{DB_NAME}] does not exist.")
        return
    if input("  Type 'yes' to confirm TRUNCATE all tables: ").strip().lower() != "yes":
        print("  Cancelled.")
        return
    conn = get_connection(DB_NAME)
    try:
        conn.autocommit(True)
        cur = conn.cursor()
        tables = [
            "sw_film_characters", "sw_film_planets", "sw_film_starships",
            "sw_film_vehicles", "sw_film_species",
            "sw_person_species", "sw_person_vehicles", "sw_person_starships",
            "sw_planet_residents",
            "sw_people", "sw_species", "sw_vehicles", "sw_starships",
            "sw_films", "sw_planets",
        ]
        for t in tables:
            cur.execute(
                "SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = %s",
                (t,),
            )
            if cur.fetchone()[0]:
                cur.execute(f"DELETE FROM {t}")
                log.info("Cleared %s", t)
    finally:
        conn.close()


def drop_database() -> None:
    """Drop the Starwars database."""
    if not database_exists(DB_NAME):
        print(f"  Database [{DB_NAME}] does not exist.")
        return
    if input(f"  Type 'DROP' to confirm dropping database [{DB_NAME}]: ").strip() != "DROP":
        print("  Cancelled.")
        return
    conn = get_connection()
    try:
        conn.autocommit(True)
        cur = conn.cursor()
        cur.execute(
            "SELECT COUNT(*) FROM sys.databases WHERE name = %s", (DB_NAME,)
        )
        if cur.fetchone()[0]:
            cur.execute(
                f"ALTER DATABASE [{DB_NAME}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE"
            )
            cur.execute(f"DROP DATABASE [{DB_NAME}]")
            log.info("Database [%s] dropped", DB_NAME)
    finally:
        conn.close()


def print_menu() -> None:
    """Print the main menu."""
    print()
    print("=" * 50)
    print("         STARWARS DB IMPORTER")
    print("=" * 50)
    print("  --- Setup ---")
    print("  1.  Create database & tables")
    print("  --- Import ---")
    print("  2.  Import: people")
    print("  3.  Import: films")
    print("  4.  Import: planets")
    print("  5.  Import: species")
    print("  6.  Import: vehicles")
    print("  7.  Import: starships")
    print("  8.  Import: ALL (in correct order)")
    print("  --- Show from DB ---")
    print("  9.  Show: people")
    print(" 10.  Show: films")
    print(" 11.  Show: planets")
    print(" 12.  Show: species")
    print(" 13.  Show: vehicles")
    print(" 14.  Show: starships")
    print("  --- Utilities ---")
    print(" 15.  Show statistics (row counts)")
    print(" 16.  Backup database")
    print(" 17.  Truncate all tables")
    print(" 18.  Drop database")
    print("  0.  Exit")
    print("=" * 50)


def _setup_database() -> None:
    create_database(DB_NAME)
    create_schema()
    print(f"  Database [{DB_NAME}] and tables are ready.")


def _import_resource(resource: str) -> None:
    if ensure_ready_for_import():
        import_one(resource)


def _import_all() -> None:
    if ensure_ready_for_import():
        import_all()


MENU_ACTIONS = {
    "0": lambda: (_ for _ in ()).throw(SystemExit(0)),
    "1": _setup_database,
    "2": lambda: _import_resource("people"),
    "3": lambda: _import_resource("films"),
    "4": lambda: _import_resource("planets"),
    "5": lambda: _import_resource("species"),
    "6": lambda: _import_resource("vehicles"),
    "7": lambda: _import_resource("starships"),
    "8": _import_all,
    "9": show_people,
    "10": show_films,
    "11": show_planets,
    "12": show_species,
    "13": show_vehicles,
    "14": show_starships,
    "15": show_statistics,
    "16": backup_database,
    "17": truncate_all,
    "18": drop_database,
}


def main() -> int:
    """Main entry point."""
    print(f"Connected to MSSQL {DB_IP}:{DB_PORT} as {DB_USER}")
    print(f"Log file: {LOG_FILE}")
    while True:
        try:
            print_menu()
            choice = input("Choice> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye.")
            return 0

        try:
            action = MENU_ACTIONS.get(choice)
            if action is None:
                print("  Invalid choice.")
            else:
                action()
        except SystemExit:
            print("Bye.")
            return 0
        except Exception as e:
            log.error("Error: %s", e)
            print(f"  Error: {e}")


if __name__ == "__main__":
    sys.exit(main())
