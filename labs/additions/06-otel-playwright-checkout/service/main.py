"""Entrypoint: uvicorn service.main:app --port 8000"""
from service import telemetry

telemetry.configure()

from service.app import create_app  # noqa: E402

app = create_app()
