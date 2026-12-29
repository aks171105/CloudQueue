import time
from datetime import datetime, timedelta
from decimal import Decimal
from uuid import UUID

from botocore.exceptions import BotoCoreError, ClientError

from common import digest, identifier, log, now, parse, validate
from storage import persist


def decode(body: str) -> dict:
    data = parse(body, 8192)
    if set(data) != set(
        "order correlation_id request_id submitted_at schema_version payload_hash".split()
    ):
        raise ValueError
    order = validate(data.pop("order"))
    if (
        type(data["schema_version"]) is not int
        or data["schema_version"] != 1
        or data["payload_hash"] != digest(order)
    ):
        raise ValueError
    identifier(data["request_id"])
    UUID(identifier(data["correlation_id"]))
    if datetime.fromisoformat(data["submitted_at"]).utcoffset() != timedelta():
        raise ValueError
    return {
        **order,
        **data,
        "status": "PROCESSED",
        "processed_at": now(),
        "total_amount": str(Decimal(order["unit_price"]) * order["quantity"]),
    }


def handler(event: dict, context) -> dict:
    failures = []
    for record in event["Records"]:
        start = time.monotonic()
        info = dict(
            message_id=record["messageId"],
            receive_count=record.get("attributes", {}).get("ApproximateReceiveCount"),
        )
        try:
            item = decode(record.get("body"))
        except (ValueError, TypeError, RecursionError, OverflowError):
            outcome = "Invalid"
        else:
            info.update(
                order_id=item["order_id"], correlation_id=item["correlation_id"]
            )
            try:
                outcome = persist(item)
            except (ClientError, BotoCoreError):
                outcome = "DatabaseError"
            except Exception:
                outcome = "Unexpected"
        failed = outcome not in ("Processed", "Duplicate")
        if failed:
            failures.append({"itemIdentifier": record["messageId"]})
        log(outcome, context, start, outcome if failed else "", **info)
    return {"batchItemFailures": failures}
