import time

from common import identifier, log, response
from storage import read


def handler(event: dict, context) -> dict:
    start = time.monotonic()
    try:
        key = identifier((event.get("pathParameters") or {}).get("order_id"))
    except ValueError:
        return response(400, {"error": "Invalid order ID"})
    try:
        item = read(key)
    except Exception as exc:
        log("ReadFailed", context, start, type(exc).__name__, order_id=key)
        return response(503, {"error": "Storage unavailable"})
    if not item:
        return response(404, {"error": "Order not found"})
    log(
        "Retrieved", context, start, order_id=key, correlation_id=item["correlation_id"]
    )
    return response(
        200, {k: v for k, v in item.items() if k not in ("payload_hash", "request_id")}
    )
