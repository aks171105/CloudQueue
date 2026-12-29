import hashlib
import json
import os
import re
import time
from datetime import UTC, datetime
from decimal import Decimal
from functools import lru_cache

import boto3
from botocore.config import Config


def now() -> str:
    return datetime.now(UTC).isoformat()


def identifier(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value):
        raise ValueError
    return value


def unique(pairs: list) -> dict:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def parse(body: str, limit: int = 4096) -> dict:
    if not isinstance(body, str) or len(body.encode()) > limit:
        raise ValueError
    value = json.loads(body, object_pairs_hook=unique)
    if not isinstance(value, dict):
        raise ValueError
    return value


def validate(order: dict) -> dict:
    if not isinstance(order, dict) or set(order) != set(
        "order_id customer_id product_id quantity unit_price currency".split()
    ):
        raise ValueError
    for key in ("order_id", "customer_id", "product_id"):
        identifier(order[key])
    n, p = order["quantity"], order["unit_price"]
    if type(n) is not int or not 1 <= n <= 10000:
        raise ValueError
    if (
        not isinstance(p, str)
        or not re.fullmatch(r"(0|[1-9][0-9]{0,8})(\.[0-9]{1,2})?", p)
        or Decimal(p) <= 0
    ):
        raise ValueError
    if order["currency"] not in ("INR", "USD", "EUR"):
        raise ValueError
    return {**order, "unit_price": f"{Decimal(p):.2f}"}


def digest(order: dict) -> str:
    return hashlib.sha256(
        json.dumps(order, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


@lru_cache
def client(service: str):
    endpoint = os.getenv("LOCAL_ENDPOINT")
    options = {}
    if (
        os.getenv("MODE") == "aws"
        and os.getenv("AWS_LAMBDA_FUNCTION_NAME")
        and not endpoint
    ):
        pass
    elif endpoint in ("http://moto:5000", "http://127.0.0.1:5000"):
        options = dict(
            endpoint_url=endpoint,
            aws_access_key_id="test",
            aws_secret_access_key="test",
            region_name="us-east-1",
        )
    else:
        raise RuntimeError("Unsafe endpoint")
    return boto3.client(
        service,
        config=Config(
            connect_timeout=1,
            read_timeout=2,
            retries={"total_max_attempts": 2},
            ignore_configured_endpoint_urls=True,
        ),
        **options,
    )


def response(status: int, data: dict) -> dict:
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(data, allow_nan=False),
    }


def log(operation: str, context, start: float, error: str = "", **fields) -> None:
    print(
        json.dumps(
            dict(
                timestamp=now(),
                level="ERROR" if error else "INFO",
                operation=operation,
                function=getattr(context, "function_name", "local"),
                request_id=context.aws_request_id,
                duration_ms=round((time.monotonic() - start) * 1000, 2),
                error=error,
                **fields,
            )
        ),
        flush=True,
    )
