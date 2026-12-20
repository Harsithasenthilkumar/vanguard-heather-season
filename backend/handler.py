"""Lambda entry point: HTTP in, engine call, HTTP out. No knitting logic lives here."""

from __future__ import annotations

import base64
import binascii
import json
import logging
import os
import secrets
import time
from typing import Any

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError, ConnectTimeoutError, ReadTimeoutError

import ai_design
import motif_picture
import photo
from engine import blindbox
from engine.calculators import calculate
from engine.design import design
from engine.options import options

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

_BEDROCK_CONFIG = Config(connect_timeout=5, read_timeout=22, retries={"max_attempts": 2, "mode": "standard"})
_DDB_CONFIG = Config(connect_timeout=3, read_timeout=5, retries={"max_attempts": 2, "mode": "standard"})
_THROTTLE_CODES = {
    "ThrottlingException",
    "TooManyRequestsException",
    "ServiceUnavailableException",
    "ProvisionedThroughputExceededException",
}

_table: Any = None
_bedrock: Any = None
_bedrock_text: Any = None
_bedrock_picture: Any = None


def _designs_table() -> Any:
    global _table
    if _table is None:
        _table = boto3.resource("dynamodb", config=_DDB_CONFIG).Table(os.environ["TABLE_NAME"])
    return _table


def _bedrock_client() -> Any:
    global _bedrock
    if _bedrock is None:
        _bedrock = boto3.client(
            "bedrock-runtime",
            region_name=os.environ["PHOTO_MODEL_REGION"],
            config=_BEDROCK_CONFIG,
        )
    return _bedrock


def _bedrock_text_client() -> Any:
    global _bedrock_text
    if _bedrock_text is None:
        _bedrock_text = boto3.client(
            "bedrock-runtime",
            region_name=os.environ["DESIGN_MODEL_REGION"],
            config=_BEDROCK_CONFIG,
        )
    return _bedrock_text


def _bedrock_picture_client() -> Any:
    global _bedrock_picture
    if _bedrock_picture is None:
        _bedrock_picture = boto3.client(
            "bedrock-runtime",
            region_name=os.environ["MOTIF_MODEL_REGION"],
            config=_BEDROCK_CONFIG,
        )
    return _bedrock_picture


def _response(status: int, body: dict[str, Any]) -> dict[str, Any]:
    return {"statusCode": status, "headers": {"Content-Type": "application/json"}, "body": json.dumps(body)}


def _json_body(event: dict[str, Any]) -> dict[str, Any]:
    raw = event.get("body") or ""
    if event.get("isBase64Encoded"):
        try:
            raw = base64.b64decode(raw).decode("utf-8")
        except (binascii.Error, UnicodeDecodeError) as e:
            raise ValueError("request body must be valid UTF-8 JSON") from e
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError("request body must be valid JSON") from e
    if not isinstance(data, dict):
        raise ValueError("request body must be a JSON object")
    return data


def _path_param(event: dict[str, Any], name: str) -> str:
    params = event.get("pathParameters") or {}
    value = params.get(name)
    if not isinstance(value, str) or not value:
        raise ValueError(f"missing path parameter: {name}")
    return value


def _save(data: dict[str, Any]) -> dict[str, Any]:
    design(data)  # only designs the engine can make are saved
    design_id = secrets.token_urlsafe(6)
    item = {"id": design_id, "request": json.dumps(data), "created_at": int(time.time())}
    _designs_table().put_item(Item=item)
    return {"id": design_id}


def _load(design_id: str) -> dict[str, Any] | None:
    item = _designs_table().get_item(Key={"id": design_id}).get("Item")
    if item is None:
        return None
    request = json.loads(item["request"])
    return {"request": request, "design": design(request)}


def _map_client_error(err: ClientError) -> dict[str, Any]:
    code = err.response.get("Error", {}).get("Code", "")
    logger.warning("AWS ClientError (%s): %s", code, err)
    if code in _THROTTLE_CODES:
        return _response(429, {"error": "The AI is busy right now. Wait a few seconds and try again."})
    if code == "ModelTimeoutException":
        return _response(504, {"error": "The AI took too long to finish. Press try again."})
    if code == "ValidationException":
        return _response(400, {"error": "The AI model couldn't use that input. Try adjusting your choices."})
    return _response(502, {"error": "The AI service returned an unexpected error. Please try again."})


def lambda_handler(event: dict[str, Any], context: object) -> dict[str, Any]:
    route = event.get("routeKey")
    try:
        if route == "GET /options":
            return _response(200, options())
        if route == "POST /design":
            return _response(200, design(_json_body(event)))
        if route == "GET /quiz":
            return _response(200, blindbox.questions())
        if route == "POST /quiz":
            return _response(200, blindbox.build(_json_body(event)))
        if route == "POST /designs":
            return _response(201, _save(_json_body(event)))
        if route == "POST /ai-motif":
            return _response(200, ai_design.design(_bedrock_text_client(), _json_body(event)))
        if route == "POST /motif-picture":
            return _response(200, motif_picture.generate(_bedrock_picture_client(), _json_body(event)))
        if route == "POST /photo":
            return _response(200, photo.generate(_bedrock_client(), _json_body(event)))
        if route == "POST /calc/{tool}":
            return _response(200, calculate(_path_param(event, "tool"), _json_body(event)))
        if route == "GET /designs/{id}":
            loaded = _load(_path_param(event, "id"))
            if loaded is None:
                return _response(404, {"error": "no saved design with that link"})
            return _response(200, loaded)
        return _response(404, {"error": f"unknown route: {route}"})
    except ValueError as e:
        return _response(400, {"error": str(e)})
    except (ReadTimeoutError, ConnectTimeoutError):
        logger.warning("Upstream timeout on route %s", route)
        return _response(504, {"error": "The AI took too long to respond. Please try again."})
    except ClientError as e:
        return _map_client_error(e)
    except BotoCoreError:
        logger.exception("BotoCoreError on route %s", route)
        return _response(502, {"error": "Temporary connection error with AWS. Please try again."})
    except Exception:
        logger.exception("Unhandled error on route %s", route)
        return _response(500, {"error": "Something went wrong on the server. Please try again."})
