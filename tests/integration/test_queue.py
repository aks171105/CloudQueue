import json
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

import producer
import storage
import worker
from common import client
from local import context, init, tick


def test_redrive(order, monkeypatch):
    q, dead = init("Demo" + uuid.uuid4().hex)
    sqs = client("sqs")

    def send(data):
        assert (
            producer.handler({"body": json.dumps(data)}, context("producer"))[
                "statusCode"
            ]
            == 202
        )

    send(order)
    poison = sqs.send_message(QueueUrl=q, MessageBody="{")["MessageId"]
    with monkeypatch.context() as patch:
        patch.setenv("TABLE", "MissingTable")
        first = tick(q)
    assert len(first) == 2 and storage.read("abc") is None
    time.sleep(3.3)
    second = tick(q)
    assert {m["messageId"] for m in second} == {m["messageId"] for m in first}
    original = storage.read("abc")
    assert original["total_amount"] == "6.30"
    send(order)
    send(order | {"quantity": 7})
    assert len(tick(q)) == 2
    time.sleep(3.3)
    assert len(tick(q)) == 2
    time.sleep(3.3)
    assert len(tick(q)) == 1
    time.sleep(3.3)
    assert not tick(q)
    failed = sqs.receive_message(QueueUrl=dead, MaxNumberOfMessages=5)["Messages"]
    print("DLQ", [m["MessageId"] for m in failed])
    assert len(failed) == 2 and poison in {m["MessageId"] for m in failed}
    assert storage.read("abc") == original
    assert (
        client("dynamodb").scan(TableName=__import__("os").environ["TABLE"])["Count"]
        == 1
    )


def test_race(order):
    q, _ = init("Race" + uuid.uuid4().hex)
    producer.handler({"body": json.dumps(order)}, context("producer"))
    msg = client("sqs").receive_message(QueueUrl=q)["Messages"][0]
    item = worker.decode(msg["Body"])
    with ThreadPoolExecutor(4) as pool:
        outcomes = list(pool.map(storage.persist, [item] * 4))
    print(outcomes)
    assert sorted(outcomes) == ["Duplicate"] * 3 + ["Processed"]
