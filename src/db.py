"""Database operations for Starwars DB."""

from __future__ import annotations

import logging
import os
from pathlib import Path

import pymssql
from dotenv import load_dotenv

load_dotenv()

DB_NAME = "Starwars"
DB_IP = os.environ.get("DB_IP", "")
DB_USER = os.environ.get("DB_USER", "")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
DB_PORT = 1433

log = logging.getLogger("starwars.db")


def get_connection(database: str | None = None) -> pymssql.Connection:
    """Create and return a new database connection."""
    params = {
        "server": DB_IP,
        "user": DB_USER,
        "password": DB_PASSWORD,
        "port": DB_PORT,
        "login_timeout": 10,
    }
    if database:
        params["database"] = database
    return pymssql.connect(**params)


def database_exists(name: str) -> bool:
    """Check if a database exists."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT DB_ID(%s)", (name,))
        row = cur.fetchone()
        return bool(row and row[0] is not None)
    finally:
        conn.close()


def create_database(name: str) -> None:
    """Create database if it doesn't exist."""
    conn = get_connection()
    try:
        conn.autocommit(True)
        cur = conn.cursor()
        cur.execute(f"IF DB_ID(%s) IS NULL CREATE DATABASE [{name}]", (name,))
        log.info("Database [%s] ensured", name)
    finally:
        conn.close()


def create_schema() -> None:
    """Create all Starwars tables if they don't exist."""
    from .importer import DDL_STATEMENTS
    conn = get_connection(DB_NAME)
    try:
        conn.autocommit(True)
        cur = conn.cursor()
        for ddl in DDL_STATEMENTS:
            cur.execute(ddl)
        log.info("Schema ensured (all tables created if missing)")
    finally:
        conn.close()


def fetch_rows(conn: pymssql.Connection, sql: str, params: tuple = ()) -> tuple[list[str], list[tuple]]:
    """Execute query and return headers and rows."""
    cur = conn.cursor()
    cur.execute(sql, params)
    headers = [c[0] for c in cur.description]
    return headers, cur.fetchall()


def table_exists(conn: pymssql.Connection, table_name: str) -> bool:
    """Check if a table exists in the current database."""
    cur = conn.cursor()
    cur.execute(
        "SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = %s",
        (table_name,),
    )
    return bool(cur.fetchone()[0])
