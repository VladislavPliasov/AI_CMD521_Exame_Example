"""SWAPI API client functions."""

from __future__ import annotations

import logging

import httpx

BASE_URL = "https://swapi.info/api"

log = logging.getLogger("starwars.api")


def fetch_resource(resource: str) -> list[dict]:
    """Fetch all items for a SWAPI resource."""
    log.info("Fetching %s from SWAPI...", resource)
    resp = httpx.get(f"{BASE_URL}/{resource}", timeout=30)
    resp.raise_for_status()
    data = resp.json()
    log.info("Fetched %d %s", len(data), resource)
    return data


def fetch_one(resource: str, item_id: int) -> dict:
    """Fetch a single item by ID."""
    resp = httpx.get(f"{BASE_URL}/{resource}/{item_id}", timeout=30)
    resp.raise_for_status()
    return resp.json()


def resolve_url(url: str) -> dict:
    """Fetch and return JSON from a SWAPI URL reference."""
    resp = httpx.get(url, timeout=30)
    resp.raise_for_status()
    return resp.json()
