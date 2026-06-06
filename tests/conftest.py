"""Pytest configuration and shared fixtures."""

import pytest


@pytest.fixture
def sample_planet():
    """Sample SWAPI planet data."""
    return {
        "url": "https://swapi.info/api/planets/1/",
        "name": "Tatooine",
        "rotation_period": "23",
        "orbital_period": "304",
        "diameter": "10465",
        "climate": "arid",
        "gravity": "1 standard",
        "terrain": "desert",
        "surface_water": "1",
        "population": "200000",
        "created": "2014-12-09T13:50:49.641000Z",
        "edited": "2014-12-20T21:17:50.319000Z",
    }


@pytest.fixture
def sample_film():
    """Sample SWAPI film data."""
    return {
        "url": "https://swapi.info/api/films/1/",
        "title": "A New Hope",
        "episode_id": 4,
        "opening_crawl": "It is a period of civil war...",
        "director": "George Lucas",
        "producer": "Gary Kurtz, Rick McCallum",
        "release_date": "1977-05-25",
        "created": "2014-12-10T14:23:31.880000Z",
        "edited": "2014-12-20T19:49:45.256000Z",
    }


@pytest.fixture
def sample_person():
    """Sample SWAPI person data."""
    return {
        "url": "https://swapi.info/api/people/1/",
        "name": "Luke Skywalker",
        "height": "172",
        "mass": "77",
        "hair_color": "blond",
        "skin_color": "fair",
        "eye_color": "blue",
        "birth_year": "19BBY",
        "gender": "male",
        "homeworld": "https://swapi.info/api/planets/1/",
        "created": "2014-12-09T13:50:51.644000Z",
        "edited": "2014-12-20T21:17:56.891000Z",
    }
