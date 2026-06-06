#!/usr/bin/env python3
"""Starwars DB Importer — import SWAPI data into MSSQL Starwars database.

This module provides backward compatibility. The code has been refactored into:
- src/models.py   - Pydantic models for validation
- src/db.py       - Database operations
- src/api.py      - SWAPI API client
- src/utils.py    - Utility functions
- src/importer.py - Import logic and DDL statements
- src/cli.py      - Menu system and CLI entry point

Usage:
    python src/starwars_importer.py
    # or
    python -m src.cli
"""
from __future__ import annotations

import sys
from src.cli import main

if __name__ == "__main__":
    sys.exit(main())
