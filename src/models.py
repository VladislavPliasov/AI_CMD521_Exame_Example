"""Pydantic models for SWAPI data validation."""

from __future__ import annotations

from pydantic import BaseModel, Field


class SWAPIResource(BaseModel):
    """Base model for all SWAPI resources."""
    url: str
    created: str = ""
    edited: str = ""


class Planet(SWAPIResource):
    """SWAPI Planet model."""
    id: int = Field(..., alias="url_id")
    name: str
    rotation_period: str = ""
    orbital_period: str = ""
    diameter: str = ""
    climate: str = ""
    gravity: str = ""
    terrain: str = ""
    surface_water: str = ""
    population: str = ""


class Film(SWAPIResource):
    """SWAPI Film model."""
    id: int = Field(..., alias="url_id")
    title: str
    episode_id: int = 0
    opening_crawl: str = ""
    director: str = ""
    producer: str = ""
    release_date: str = ""


class Person(SWAPIResource):
    """SWAPI Person model."""
    id: int = Field(..., alias="url_id")
    name: str
    height: str = ""
    mass: str = ""
    hair_color: str = ""
    skin_color: str = ""
    eye_color: str = ""
    birth_year: str = ""
    gender: str = ""
    homeworld_id: int | None = None


class Species(SWAPIResource):
    """SWAPI Species model."""
    id: int = Field(..., alias="url_id")
    name: str
    classification: str = ""
    designation: str = ""
    average_height: str = ""
    skin_colors: str = ""
    hair_colors: str = ""
    eye_colors: str = ""
    average_lifespan: str = ""
    homeworld_id: int | None = None
    language: str = ""


class Vehicle(SWAPIResource):
    """SWAPI Vehicle model."""
    id: int = Field(..., alias="url_id")
    name: str
    model: str = ""
    manufacturer: str = ""
    cost_in_credits: str = ""
    length: str = ""
    max_atmosphering_speed: str = ""
    crew: str = ""
    passengers: str = ""
    cargo_capacity: str = ""
    consumables: str = ""
    vehicle_class: str = ""


class Starship(SWAPIResource):
    """SWAPI Starship model."""
    id: int = Field(..., alias="url_id")
    name: str
    model: str = ""
    manufacturer: str = ""
    cost_in_credits: str = ""
    length: str = ""
    max_atmosphering_speed: str = ""
    crew: str = ""
    passengers: str = ""
    cargo_capacity: str = ""
    consumables: str = ""
    hyperdrive_rating: str = ""
    mglt: str = ""
    starship_class: str = ""


def url_to_id(url: str | None) -> int | None:
    """Extract numeric ID from SWAPI URL."""
    import re
    if not url:
        return None
    m = re.search(r"/(\d+)/?$", url)
    return int(m.group(1)) if m else None
