import json
import re
import sys
import time
import uuid
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import boto3
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest

session = boto3.Session()
base = sys.argv[1]
if not re.fullmatch(
    r"https://[a-z0-9]+\.execute-api\."
    + re.escape(session.region_name)
    + r"\.amazonaws\.com/dev",
    base,
):
    raise ValueError("Unexpected endpoint")


def call(path, payload=None):
    method = "POST" if payload else "GET"
    body = json.dumps(payload).encode() if payload else None
    req = AWSRequest(
        method=method,
        url=base + path,
        data=body,
        headers={"Content-Type": "application/json"},
    )
    SigV4Auth(
        session.get_credentials().get_frozen_credentials(),
        "execute-api",
        session.region_name,
    ).add_auth(req)
    with urlopen(Request(req.url, body, dict(req.headers)), timeout=8) as result:
        if result.status != (202 if payload else 200):
            raise RuntimeError(result.status)
        return json.load(result)


key = uuid.uuid4().hex
order = dict(
    order_id=key,
    customer_id="smoke",
    product_id="sample",
    quantity=2,
    unit_price="1.10",
    currency="INR",
)
sent = call("/orders", order)
for _ in range(10):
    time.sleep(2)
    try:
        stored = call("/orders/" + key)
    except HTTPError as exc:
        if exc.code != 404:
            raise
        continue
    if (
        stored["correlation_id"] != sent["correlation_id"]
        or stored["total_amount"] != "2.20"
    ):
        raise RuntimeError("Incorrect order")
    break
else:
    raise RuntimeError("Order missing")
