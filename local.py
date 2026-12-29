import json
import os
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace

import producer
import retrieval
import worker
from common import client, response


def context(name: str):
    return SimpleNamespace(function_name=name, aws_request_id=str(uuid.uuid4()))


def init(prefix: str) -> tuple:
    sqs = client("sqs")
    db = client("dynamodb")
    if prefix not in db.list_tables()["TableNames"]:
        db.create_table(
            TableName=prefix,
            KeySchema=[dict(AttributeName="order_id", KeyType="HASH")],
            AttributeDefinitions=[dict(AttributeName="order_id", AttributeType="S")],
            BillingMode="PAY_PER_REQUEST",
        )
    dlq = sqs.create_queue(QueueName=prefix + "-dead")["QueueUrl"]
    arn = sqs.get_queue_attributes(QueueUrl=dlq, AttributeNames=["QueueArn"])[
        "Attributes"
    ]["QueueArn"]
    queue = sqs.create_queue(
        QueueName=prefix,
        Attributes={
            "VisibilityTimeout": "3",
            "RedrivePolicy": json.dumps(
                dict(deadLetterTargetArn=arn, maxReceiveCount=3)
            ),
        },
    )["QueueUrl"]
    os.environ.update(TABLE=prefix, QUEUE_URL=queue)
    return queue, dlq


def tick(queue: str) -> list:
    sqs = client("sqs")
    messages = sqs.receive_message(
        QueueUrl=queue,
        MaxNumberOfMessages=5,
        WaitTimeSeconds=1,
        AttributeNames=["ApproximateReceiveCount"],
    ).get("Messages", [])
    records = [
        dict(messageId=m["MessageId"], body=m["Body"], attributes=m["Attributes"])
        for m in messages
    ]
    failed = worker.handler({"Records": records}, context("worker"))[
        "batchItemFailures"
    ]
    for m in messages:
        if {"itemIdentifier": m["MessageId"]} not in failed:
            sqs.delete_message(QueueUrl=queue, ReceiptHandle=m["ReceiptHandle"])
    return records


def poll(queue: str) -> None:
    while True:
        try:
            tick(queue)
        except Exception as exc:
            print(type(exc).__name__, flush=True)
            time.sleep(1)


class API(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, result):
        body = result["body"].encode()
        self.send_response(result["statusCode"])
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/orders":
            return self.send_error(404)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 4096:
                raise ValueError
            body = self.rfile.read(size).decode()
        except ValueError:
            return self.reply(response(400, {"error": "Invalid body"}))
        self.reply(producer.handler({"body": body}, context("producer")))

    def do_GET(self):
        if self.path == "/health":
            return self.reply(response(200, {"api": "up"}))
        if not self.path.startswith("/orders/"):
            return self.send_error(404)
        self.reply(
            retrieval.handler(
                {"pathParameters": {"order_id": self.path[8:]}}, context("retrieval")
            )
        )


if __name__ == "__main__":
    queue, _ = init("Orders")
    threading.Thread(target=poll, args=(queue,), daemon=True).start()
    APIserver = ThreadingHTTPServer(
        (
            "0.0.0.0"
            if os.environ["LOCAL_ENDPOINT"] == "http://moto:5000"
            else "127.0.0.1",
            8080,
        ),
        API,
    )
    APIserver.serve_forever()
