"""Publish the contract's problem responses alongside FastAPI's live success schemas."""

from functools import lru_cache
from pathlib import Path

import yaml
from fastapi import FastAPI


@lru_cache
def _contract() -> dict:
    path = Path(__file__).resolve().parents[3] / "docs" / "openapi.yml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def document_errors(app: FastAPI) -> None:
    schema = app.openapi()
    contract = _contract()
    schema["components"]["schemas"]["Error"] = contract["components"]["schemas"]["Error"]
    schema["components"]["responses"] = contract["components"]["responses"]
    for path, methods in schema["paths"].items():
        if path not in contract["paths"]:
            continue
        for method, operation in methods.items():
            responses = operation["responses"]
            # RequestValidationError is mapped to HTTP 400 by the application.
            responses.pop("422", None)
            for code, response in contract["paths"][path][method]["responses"].items():
                if int(code) >= 400:
                    responses[code] = response
