import os

from boto3.dynamodb.types import TypeDeserializer, TypeSerializer
from botocore.exceptions import ClientError

from common import client


def read(key: str) -> dict | None:
    item = (
        client("dynamodb")
        .get_item(
            TableName=os.environ["TABLE"],
            Key={"order_id": {"S": key}},
            ConsistentRead=True,
        )
        .get("Item")
    )
    if item:
        data = {k: TypeDeserializer().deserialize(v) for k, v in item.items()}
        for k in ("quantity", "schema_version"):
            data[k] = int(data[k])
        return data


def persist(item: dict) -> str:
    try:
        client("dynamodb").put_item(
            TableName=os.environ["TABLE"],
            Item={k: TypeSerializer().serialize(v) for k, v in item.items()},
            ConditionExpression="attribute_not_exists(order_id)",
        )
        return "Processed"
    except ClientError as exc:
        if exc.response["Error"]["Code"] != "ConditionalCheckFailedException":
            raise
        existing = read(item["order_id"])
        if not existing:
            raise
        return (
            "Duplicate"
            if existing["payload_hash"] == item["payload_hash"]
            else "Conflict"
        )
