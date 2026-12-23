"""ASGI entrypoint: uvicorn app:app --reload"""

from flood_alert.api import app

__all__ = ["app"]
