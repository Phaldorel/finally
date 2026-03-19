"""Database module for FinAlly backend.

Exports init_db() and get_db() for use by the FastAPI application.
"""

from .connection import get_db, init_db

__all__ = ["init_db", "get_db"]
