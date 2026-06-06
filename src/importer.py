"""Import logic for SWAPI data into MSSQL."""

from __future__ import annotations

import logging
import re

from .api import fetch_resource
from .db import get_connection, DB_NAME

log = logging.getLogger("starwars.importer")


def url_to_id(url: str | None) -> int | None:
    """Extract numeric ID from SWAPI URL."""
    if not url:
        return None
    m = re.search(r"/(\d+)/?$", url)
    return int(m.group(1)) if m else None


def upsert_rows(cur, table: str, id_col: str, all_cols: list[str], rows: list[tuple]) -> int:
    """Upsert rows using MERGE statement."""
    if not rows:
        return 0
    placeholders = ",".join(["%s"] * len(all_cols))
    col_list = ",".join(all_cols)
    src_cols = ",".join([f"source.{c}" for c in all_cols])
    updates = ",".join([f"{c}=source.{c}" for c in all_cols if c != id_col])
    sql = (
        f"MERGE INTO {table} AS target "
        f"USING (VALUES ({placeholders})) AS source ({col_list}) "
        f"ON target.{id_col} = source.{id_col} "
        f"WHEN MATCHED THEN UPDATE SET {updates} "
        f"WHEN NOT MATCHED THEN INSERT ({col_list}) VALUES ({src_cols});"
    )
    cur.executemany(sql, rows)
    return cur.rowcount


def replace_junction_batch(cur, table: str, parent_col: str, child_col: str,
                           parent_id: int, child_urls: list[str]) -> int:
    """Replace junction table entries for a parent (batch delete + insert)."""
    cur.execute(f"DELETE FROM {table} WHERE {parent_col} = %s", (parent_id,))
    child_ids = [cid for u in child_urls if u and (cid := url_to_id(u)) is not None]
    if not child_ids:
        return 0
    rows = [(parent_id, cid) for cid in child_ids]
    cur.executemany(
        f"INSERT INTO {table} ({parent_col}, {child_col}) VALUES (%s, %s)", rows
    )
    return len(rows)


def flatten_planet(item: dict) -> tuple:
    """Flatten SWAPI planet item to tuple."""
    return (
        url_to_id(item["url"]),
        item["name"],
        item.get("rotation_period", ""),
        item.get("orbital_period", ""),
        item.get("diameter", ""),
        item.get("climate", ""),
        item.get("gravity", ""),
        item.get("terrain", ""),
        item.get("surface_water", ""),
        item.get("population", ""),
        item["url"],
        item.get("created", ""),
        item.get("edited", ""),
    )


PLANET_COLS = [
    "id", "name", "rotation_period", "orbital_period", "diameter", "climate",
    "gravity", "terrain", "surface_water", "population", "url", "created", "edited",
]


def flatten_film(item: dict) -> tuple:
    """Flatten SWAPI film item to tuple."""
    return (
        url_to_id(item["url"]),
        item["title"],
        item["episode_id"],
        item.get("opening_crawl", ""),
        item.get("director", ""),
        item.get("producer", ""),
        item.get("release_date", ""),
        item["url"],
        item.get("created", ""),
        item.get("edited", ""),
    )


FILM_COLS = [
    "id", "title", "episode_id", "opening_crawl", "director", "producer",
    "release_date", "url", "created", "edited",
]


def flatten_person(item: dict) -> tuple:
    """Flatten SWAPI person item to tuple."""
    return (
        url_to_id(item["url"]),
        item["name"],
        item.get("height", ""),
        item.get("mass", ""),
        item.get("hair_color", ""),
        item.get("skin_color", ""),
        item.get("eye_color", ""),
        item.get("birth_year", ""),
        item.get("gender", ""),
        url_to_id(item.get("homeworld")),
        item["url"],
        item.get("created", ""),
        item.get("edited", ""),
    )


PERSON_COLS = [
    "id", "name", "height", "mass", "hair_color", "skin_color", "eye_color",
    "birth_year", "gender", "homeworld_id", "url", "created", "edited",
]


def flatten_species(item: dict) -> tuple:
    """Flatten SWAPI species item to tuple."""
    return (
        url_to_id(item["url"]),
        item["name"],
        item.get("classification", ""),
        item.get("designation", ""),
        item.get("average_height", ""),
        item.get("skin_colors", ""),
        item.get("hair_colors", ""),
        item.get("eye_colors", ""),
        item.get("average_lifespan", ""),
        url_to_id(item.get("homeworld")),
        item.get("language", ""),
        item["url"],
        item.get("created", ""),
        item.get("edited", ""),
    )


SPECIES_COLS = [
    "id", "name", "classification", "designation", "average_height", "skin_colors",
    "hair_colors", "eye_colors", "average_lifespan", "homeworld_id", "language",
    "url", "created", "edited",
]


def flatten_vehicle(item: dict) -> tuple:
    """Flatten SWAPI vehicle item to tuple."""
    return (
        url_to_id(item["url"]),
        item["name"],
        item.get("model", ""),
        item.get("manufacturer", ""),
        item.get("cost_in_credits", ""),
        item.get("length", ""),
        item.get("max_atmosphering_speed", ""),
        item.get("crew", ""),
        item.get("passengers", ""),
        item.get("cargo_capacity", ""),
        item.get("consumables", ""),
        item.get("vehicle_class", ""),
        item["url"],
        item.get("created", ""),
        item.get("edited", ""),
    )


VEHICLE_COLS = [
    "id", "name", "model", "manufacturer", "cost_in_credits", "length",
    "max_atmosphering_speed", "crew", "passengers", "cargo_capacity",
    "consumables", "vehicle_class", "url", "created", "edited",
]


def flatten_starship(item: dict) -> tuple:
    """Flatten SWAPI starship item to tuple."""
    return (
        url_to_id(item["url"]),
        item["name"],
        item.get("model", ""),
        item.get("manufacturer", ""),
        item.get("cost_in_credits", ""),
        item.get("length", ""),
        item.get("max_atmosphering_speed", ""),
        item.get("crew", ""),
        item.get("passengers", ""),
        item.get("cargo_capacity", ""),
        item.get("consumables", ""),
        item.get("hyperdrive_rating", ""),
        item.get("MGLT", ""),
        item.get("starship_class", ""),
        item["url"],
        item.get("created", ""),
        item.get("edited", ""),
    )


STARSHIP_COLS = [
    "id", "name", "model", "manufacturer", "cost_in_credits", "length",
    "max_atmosphering_speed", "crew", "passengers", "cargo_capacity",
    "consumables", "hyperdrive_rating", "mglt", "starship_class", "url", "created", "edited",
]

RESOURCE_CONFIG = {
    "planets": {"table": "sw_planets", "columns": PLANET_COLS, "flatten": flatten_planet},
    "films":   {"table": "sw_films",   "columns": FILM_COLS,   "flatten": flatten_film},
    "people":  {"table": "sw_people",  "columns": PERSON_COLS,  "flatten": flatten_person},
    "species": {"table": "sw_species", "columns": SPECIES_COLS, "flatten": flatten_species},
    "vehicles": {"table": "sw_vehicles", "columns": VEHICLE_COLS, "flatten": flatten_vehicle},
    "starships": {"table": "sw_starships", "columns": STARSHIP_COLS, "flatten": flatten_starship},
}

DDL_STATEMENTS = [
    """IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='sw_planets' AND xtype='U')
    CREATE TABLE sw_planets (
        id INT PRIMARY KEY,
        name NVARCHAR(255) NOT NULL,
        rotation_period NVARCHAR(50),
        orbital_period NVARCHAR(50),
        diameter NVARCHAR(50),
        climate NVARCHAR(500),
        gravity NVARCHAR(100),
        terrain NVARCHAR(500),
        surface_water NVARCHAR(50),
        population NVARCHAR(50),
        url NVARCHAR(500),
        created NVARCHAR(50),
        edited NVARCHAR(50)
    )""",
    """IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='sw_films' AND xtype='U')
    CREATE TABLE sw_films (
        id INT PRIMARY KEY,
        title NVARCHAR(255) NOT NULL,
        episode_id INT,
        opening_crawl NVARCHAR(MAX),
        director NVARCHAR(255),
        producer NVARCHAR(500),
        release_date NVARCHAR(20),
        url NVARCHAR(500),
        created NVARCHAR(50),
        edited NVARCHAR(50)
    )""",
    """IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='sw_people' AND xtype='U')
    CREATE TABLE sw_people (
        id INT PRIMARY KEY,
        name NVARCHAR(255) NOT NULL,
        height NVARCHAR(50),
        mass NVARCHAR(50),
        hair_color NVARCHAR(255),
        skin_color NVARCHAR(255),
        eye_color NVARCHAR(255),
        birth_year NVARCHAR(50),
        gender NVARCHAR(50),
        homeworld_id INT NULL,
        url NVARCHAR(500),
        created NVARCHAR(50),
        edited NVARCHAR(50),
        CONSTRAINT FK_sw_people_homeworld FOREIGN KEY (homeworld_id) REFERENCES sw_planets(id)
    )""",
    """IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='sw_species' AND xtype='U')
    CREATE TABLE sw_species (
        id INT PRIMARY KEY,
        name NVARCHAR(255) NOT NULL,
        classification NVARCHAR(100),
        designation NVARCHAR(100),
        average_height NVARCHAR(50),
        skin_colors NVARCHAR(500),
        hair_colors NVARCHAR(500),
        eye_colors NVARCHAR(500),
        average_lifespan NVARCHAR(50),
        homeworld_id INT NULL,
        language NVARCHAR(255),
        url NVARCHAR(500),
        created NVARCHAR(50),
        edited NVARCHAR(50),
        CONSTRAINT FK_sw_species_homeworld FOREIGN KEY (homeworld_id) REFERENCES sw_planets(id)
    )""",
    """IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='sw_vehicles' AND xtype='U')
    CREATE TABLE sw_vehicles (
        id INT PRIMARY KEY,
        name NVARCHAR(255) NOT NULL,
        model NVARCHAR(255),
        manufacturer NVARCHAR(500),
        cost_in_credits NVARCHAR(50),
        length NVARCHAR(50),
        max_atmosphering_speed NVARCHAR(50),
        crew NVARCHAR(50),
        passengers NVARCHAR(50),
        cargo_capacity NVARCHAR(50),
        consumables NVARCHAR(100),
        vehicle_class NVARCHAR(255),
        url NVARCHAR(500),
        created NVARCHAR(50),
        edited NVARCHAR(50)
    )""",
    """IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='sw_starships' AND xtype='U')
    CREATE TABLE sw_starships (
        id INT PRIMARY KEY,
        name NVARCHAR(255) NOT NULL,
        model NVARCHAR(255),
        manufacturer NVARCHAR(500),
        cost_in_credits NVARCHAR(50),
        length NVARCHAR(50),
        max_atmosphering_speed NVARCHAR(50),
        crew NVARCHAR(50),
        passengers NVARCHAR(50),
        cargo_capacity NVARCHAR(50),
        consumables NVARCHAR(100),
        hyperdrive_rating NVARCHAR(50),
        mglt NVARCHAR(50),
        starship_class NVARCHAR(255),
        url NVARCHAR(500),
        created NVARCHAR(50),
        edited NVARCHAR(50)
    )""",
    """IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='sw_film_characters' AND xtype='U')
    CREATE TABLE sw_film_characters (
        film_id INT NOT NULL,
        person_id INT NOT NULL,
        PRIMARY KEY (film_id, person_id),
        CONSTRAINT FK_fc_film FOREIGN KEY (film_id) REFERENCES sw_films(id) ON DELETE CASCADE,
        CONSTRAINT FK_fc_person FOREIGN KEY (person_id) REFERENCES sw_people(id) ON DELETE CASCADE
    )""",
    """IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='sw_film_planets' AND xtype='U')
    CREATE TABLE sw_film_planets (
        film_id INT NOT NULL,
        planet_id INT NOT NULL,
        PRIMARY KEY (film_id, planet_id),
        CONSTRAINT FK_fp_film FOREIGN KEY (film_id) REFERENCES sw_films(id) ON DELETE CASCADE,
        CONSTRAINT FK_fp_planet FOREIGN KEY (planet_id) REFERENCES sw_planets(id) ON DELETE CASCADE
    )""",
    """IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='sw_film_starships' AND xtype='U')
    CREATE TABLE sw_film_starships (
        film_id INT NOT NULL,
        starship_id INT NOT NULL,
        PRIMARY KEY (film_id, starship_id),
        CONSTRAINT FK_fs_film FOREIGN KEY (film_id) REFERENCES sw_films(id) ON DELETE CASCADE,
        CONSTRAINT FK_fs_starship FOREIGN KEY (starship_id) REFERENCES sw_starships(id) ON DELETE CASCADE
    )""",
    """IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='sw_film_vehicles' AND xtype='U')
    CREATE TABLE sw_film_vehicles (
        film_id INT NOT NULL,
        vehicle_id INT NOT NULL,
        PRIMARY KEY (film_id, vehicle_id),
        CONSTRAINT FK_fv_film FOREIGN KEY (film_id) REFERENCES sw_films(id) ON DELETE CASCADE,
        CONSTRAINT FK_fv_vehicle FOREIGN KEY (vehicle_id) REFERENCES sw_vehicles(id) ON DELETE CASCADE
    )""",
    """IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='sw_film_species' AND xtype='U')
    CREATE TABLE sw_film_species (
        film_id INT NOT NULL,
        species_id INT NOT NULL,
        PRIMARY KEY (film_id, species_id),
        CONSTRAINT FK_fsp_film FOREIGN KEY (film_id) REFERENCES sw_films(id) ON DELETE CASCADE,
        CONSTRAINT FK_fsp_species FOREIGN KEY (species_id) REFERENCES sw_species(id) ON DELETE CASCADE
    )""",
    """IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='sw_person_species' AND xtype='U')
    CREATE TABLE sw_person_species (
        person_id INT NOT NULL,
        species_id INT NOT NULL,
        PRIMARY KEY (person_id, species_id),
        CONSTRAINT FK_ps_person FOREIGN KEY (person_id) REFERENCES sw_people(id) ON DELETE CASCADE,
        CONSTRAINT FK_ps_species FOREIGN KEY (species_id) REFERENCES sw_species(id) ON DELETE CASCADE
    )""",
    """IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='sw_person_vehicles' AND xtype='U')
    CREATE TABLE sw_person_vehicles (
        person_id INT NOT NULL,
        vehicle_id INT NOT NULL,
        PRIMARY KEY (person_id, vehicle_id),
        CONSTRAINT FK_pv_person FOREIGN KEY (person_id) REFERENCES sw_people(id) ON DELETE CASCADE,
        CONSTRAINT FK_pv_vehicle FOREIGN KEY (vehicle_id) REFERENCES sw_vehicles(id) ON DELETE CASCADE
    )""",
    """IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='sw_person_starships' AND xtype='U')
    CREATE TABLE sw_person_starships (
        person_id INT NOT NULL,
        starship_id INT NOT NULL,
        PRIMARY KEY (person_id, starship_id),
        CONSTRAINT FK_pst_person FOREIGN KEY (person_id) REFERENCES sw_people(id) ON DELETE CASCADE,
        CONSTRAINT FK_pst_starship FOREIGN KEY (starship_id) REFERENCES sw_starships(id) ON DELETE CASCADE
    )""",
    """IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='sw_planet_residents' AND xtype='U')
    CREATE TABLE sw_planet_residents (
        planet_id INT NOT NULL,
        person_id INT NOT NULL,
        PRIMARY KEY (planet_id, person_id),
        CONSTRAINT FK_pr_planet FOREIGN KEY (planet_id) REFERENCES sw_planets(id) ON DELETE CASCADE,
        CONSTRAINT FK_pr_person FOREIGN KEY (person_id) REFERENCES sw_people(id) ON DELETE CASCADE
    )""",
]


def _import_resource(conn, resource: str) -> list[dict]:
    """Fetch, flatten, and upsert a single resource. Returns raw data for junction use."""
    cfg = RESOURCE_CONFIG[resource]
    data = fetch_resource(resource)
    rows = [cfg["flatten"](item) for item in data]
    cur = conn.cursor()
    n = upsert_rows(cur, cfg["table"], "id", cfg["columns"], rows)
    conn.commit()
    log.info("Upserted %d %s", n, resource)
    return data


def populate_planet_junctions(conn, data: list[dict]) -> int:
    """Populate planet_residents junction table."""
    cur = conn.cursor()
    total = 0
    for it in data:
        pid = url_to_id(it["url"])
        total += replace_junction_batch(cur, "sw_planet_residents", "planet_id", "person_id",
                                        pid, it.get("residents", []))
    conn.commit()
    log.info("Planet residents: %d junction rows", total)
    return total


def populate_film_junctions(conn, data: list[dict]) -> int:
    """Populate film junction tables."""
    cur = conn.cursor()
    total = 0
    for it in data:
        fid = url_to_id(it["url"])
        total += replace_junction_batch(cur, "sw_film_characters", "film_id", "person_id",
                                        fid, it.get("characters", []))
        total += replace_junction_batch(cur, "sw_film_planets", "film_id", "planet_id",
                                        fid, it.get("planets", []))
        total += replace_junction_batch(cur, "sw_film_starships", "film_id", "starship_id",
                                        fid, it.get("starships", []))
        total += replace_junction_batch(cur, "sw_film_vehicles", "film_id", "vehicle_id",
                                        fid, it.get("vehicles", []))
        total += replace_junction_batch(cur, "sw_film_species", "film_id", "species_id",
                                        fid, it.get("species", []))
    conn.commit()
    log.info("Film junctions: %d total rows", total)
    return total


def populate_person_junctions(conn, data: list[dict]) -> int:
    """Populate person junction tables."""
    cur = conn.cursor()
    total = 0
    for it in data:
        pid = url_to_id(it["url"])
        total += replace_junction_batch(cur, "sw_person_species", "person_id", "species_id",
                                        pid, it.get("species", []))
        total += replace_junction_batch(cur, "sw_person_vehicles", "person_id", "vehicle_id",
                                        pid, it.get("vehicles", []))
        total += replace_junction_batch(cur, "sw_person_starships", "person_id", "starship_id",
                                        pid, it.get("starships", []))
    conn.commit()
    log.info("Person junctions: %d total rows", total)
    return total


IMPORT_HANDLERS = {
    "planets": lambda conn: _import_resource(conn, "planets"),
    "films":   lambda conn: _import_resource(conn, "films"),
    "people":  lambda conn: _import_resource(conn, "people"),
    "species": lambda conn: _import_resource(conn, "species"),
    "vehicles": lambda conn: _import_resource(conn, "vehicles"),
    "starships": lambda conn: _import_resource(conn, "starships"),
}

JUNCTION_HANDLERS = {
    "planets": populate_planet_junctions,
    "films": populate_film_junctions,
    "people": populate_person_junctions,
}


def import_all() -> None:
    """Import all SWAPI resources in correct order."""
    conn = get_connection(DB_NAME)
    try:
        log.info("=== Phase 1: upsert main tables ===")
        main_data: dict[str, list[dict]] = {}
        for resource in RESOURCE_CONFIG:
            main_data[resource] = _import_resource(conn, resource)

        log.info("=== Phase 2: populate junction tables ===")
        for resource in JUNCTION_HANDLERS:
            JUNCTION_HANDLERS[resource](conn, main_data[resource])

        log.info("=== Import ALL complete ===")
    finally:
        conn.close()


def import_one(resource: str) -> None:
    """Import a single SWAPI resource."""
    conn = get_connection(DB_NAME)
    try:
        data = IMPORT_HANDLERS[resource](conn)
        if resource in JUNCTION_HANDLERS:
            try:
                JUNCTION_HANDLERS[resource](conn, data)
            except Exception as e:
                log.warning("Junction populate skipped for %s: %s", resource, e)
    finally:
        conn.close()
