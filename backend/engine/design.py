"""One entry point for every garment: a request dict in, a JSON-ready design out."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from .api import run
from .drop import DropRequest, run_drop
from .models import DesignRequest

GARMENTS = ("yoke", "drop")


def design(data: dict[str, Any]) -> dict[str, Any]:
    garment = data.get("garment", "yoke")
    if garment == "yoke":
        return {"garment": "yoke", **asdict(run(DesignRequest.from_dict(data)))}
    if garment == "drop":
        return asdict(run_drop(DropRequest.from_dict(data)))
    raise ValueError(f"garment must be one of: {', '.join(GARMENTS)}")
