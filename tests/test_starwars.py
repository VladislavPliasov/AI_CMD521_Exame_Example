"""Unit tests for Starwars DB Importer modules."""

import pytest
from src.importer import url_to_id, flatten_planet, flatten_film, flatten_person


class TestUrlToId:
    """Tests for url_to_id function."""

    def test_valid_url(self):
        assert url_to_id("https://swapi.info/api/people/1") == 1

    def test_valid_url_with_slash(self):
        assert url_to_id("https://swapi.info/api/planets/5/") == 5

    def test_invalid_url(self):
        assert url_to_id("https://swapi.info/api/people") is None

    def test_none_url(self):
        assert url_to_id(None) is None

    def test_empty_string(self):
        assert url_to_id("") is None


class TestFlattenPlanet:
    """Tests for flatten_planet function."""

    def test_basic_planet(self):
        item = {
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
        result = flatten_planet(item)
        assert result[0] == 1
        assert result[1] == "Tatooine"
        assert result[4] == "10465"
        assert result[6] == "1 standard"
        assert result[8] == "1"

    def test_planet_with_missing_fields(self):
        item = {
            "url": "https://swapi.info/api/planets/2/",
            "name": "Alderaan",
        }
        result = flatten_planet(item)
        assert result[0] == 2
        assert result[1] == "Alderaan"
        assert result[2] == ""  # rotation_period


class TestFlattenFilm:
    """Tests for flatten_film function."""

    def test_basic_film(self):
        item = {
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
        result = flatten_film(item)
        assert result[0] == 1
        assert result[1] == "A New Hope"
        assert result[2] == 4
        assert result[4] == "George Lucas"


class TestFlattenPerson:
    """Tests for flatten_person function."""

    def test_basic_person(self):
        item = {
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
        result = flatten_person(item)
        assert result[0] == 1
        assert result[1] == "Luke Skywalker"
        assert result[9] == 1  # homeworld_id

    def test_person_no_homeworld(self):
        item = {
            "url": "https://swapi.info/api/people/2/",
            "name": "C-3PO",
            "homeworld": None,
        }
        result = flatten_person(item)
        assert result[9] is None


class TestPrintRows:
    """Tests for print_rows utility function."""

    def test_empty_rows(self, capsys):
        from src.utils import print_rows
        print_rows(["id", "name"], [])
        captured = capsys.readouterr()
        assert "(no rows)" in captured.out

    def test_single_row(self, capsys):
        from src.utils import print_rows
        print_rows(["id", "name"], [(1, "Luke")])
        captured = capsys.readouterr()
        assert "1" in captured.out
        assert "Luke" in captured.out
