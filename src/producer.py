import json
import os
import time
import uuid

from common import client, digest, log, now, parse, response, validate


def handler(event: dict, context) -> dict:
    start = time.monotonic()
    try:
        if event.get("isBase64Encoded"):
            raise ValueError
        order = validate(parse(event.get("body")))
    except (ValueError, RecursionError):
        log("Rejected", context, start, "Validation")
        return response(400, {"error": "Invalid order"})
    info = dict(order_id=order["order_id"], correlation_id=str(uuid.uuid4()))
    message = dict(
        order=order,
        correlation_id=info["correlation_id"],
        request_id=context.aws_request_id,
        submitted_at=now(),
        schema_version=1,
        payload_hash=digest(order),
    )
    try:
        result = client("sqs").send_message(
            QueueUrl=os.environ["QUEUE_URL"], MessageBody=json.dumps(message)
        )
        message_id = result["MessageId"]
    except Exception as exc:
        log("PublishFailed", context, start, type(exc).__name__, **info)
        return response(503, {"error": "Queue unavailable"})
    log("Accepted", context, start, message_id=message_id, **info)
    return response(
        202,
        {
            **info,
            "status": "ACCEPTED",
            "message": "Order accepted for asynchronous processing",
        },
    )
