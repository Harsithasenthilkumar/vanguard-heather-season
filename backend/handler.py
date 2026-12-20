"""Lambda entry point: HTTP in, engine call, HTTP out. No knitting logic lives here."""

from __future__ import annotations

import base64
import json
import os
import secrets
import time
from dataclasses import asdict
from typing import Any

import boto3

from engine.api import run
from engine.calculators import calculate
from engine.models import DesignRequest

_table: Any = None


def _designs_table() -> Any:
    global _table
    if _table is None:
        _table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
    return _table


def _response(status: int, body: dict[str, Any]) -> dict[str, Any]:
    return {"statusCode": status, "headers": {"Content-Type": "application/json"}, "body": json.dumps(body)}


def _json_body(event: dict[str, Any]) -> dict[str, Any]:
    raw = event.get("body") or ""
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError("request body must be valid JSON") from e
    if not isinstance(data, dict):
        raise ValueError("request body must be a JSON object")
    return data


def _design(data: dict[str, Any]) -> dict[str, Any]:
    return asdict(run(DesignRequest.from_dict(data)))


def _save(data: dict[str, Any]) -> dict[str, Any]:
    DesignRequest.from_dict(data)  # only valid designs are saved
    design_id = secrets.token_urlsafe(6)
    item = {"id": design_id, "request": json.dumps(data), "created_at": int(time.time())}
    _designs_table().put_item(Item=item)
    return {"id": design_id}


def _load(design_id: str) -> dict[str, Any] | None:
    item = _designs_table().get_item(Key={"id": design_id}).get("Item")
    if item is None:
        return None
    request = json.loads(item["request"])
    return {"request": request, "design": _design(request)}


def lambda_handler(event: dict[str, Any], context: object) -> dict[str, Any]:
    route = event.get("routeKey")
    try:
        if route == "POST /design":
            return _response(200, _design(_json_body(event)))
        if route == "POST /designs":
            return _response(201, _save(_json_body(event)))
        if route == "POST /calc/{tool}":
            return _response(200, calculate(event["pathParameters"]["tool"], _json_body(event)))
        if route == "GET /designs/{id}":
            loaded = _load(event["pathParameters"]["id"])
            if loaded is None:
                return _response(404, {"error": "no saved design with that link"})
            return _response(200, loaded)
    except ValueError as e:
        return _response(400, {"error": str(e)})
    raise RuntimeError(f"unhandled route: {route}")
