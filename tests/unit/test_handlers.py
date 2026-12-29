import json
from unittest.mock import Mock

import pytest
from botocore.exceptions import ClientError

import common
import producer
import retrieval
import storage
import worker
from local import context

ctx = context("test")


@pytest.fixture
def sdk(monkeypatch):
    mock = Mock()
    mock.send_message.return_value = {"MessageId": "first"}
    for mod in (producer, storage):
        monkeypatch.setattr(mod, "client", lambda _: mock)
    return mock


@pytest.mark.parametrize(
    "bad",
    [
        "{",
        "[]",
        " " * 4097,
        '{"a":2,"a":1}',
        {},
        {"quantity": True},
        {"quantity": 0},
        {"quantity": 10001},
        {"unit_price": 0.12},
        {"unit_price": "0"},
        {"unit_price": "1.001"},
        {"currency": "abc"},
        {"product_id": ""},
        {"order_id": "x" * 65},
        {"other": 3},
    ],
)
def test_bad(order, sdk, bad):
    body = bad if isinstance(bad, str) else json.dumps(order | bad if bad else bad)
    assert producer.handler({"body": body}, ctx)["statusCode"] == 400
    sdk.send_message.assert_not_called()


def test_errors(order, sdk, capsys):
    sdk.send_message.side_effect = RuntimeError("secret")
    assert producer.handler({"body": json.dumps(order)}, ctx)["statusCode"] == 503
    sdk.get_item.side_effect = [{}, RuntimeError("secret")]
    for key, status in [("?", 400), ("ok", 404), ("ok", 503)]:
        assert (
            retrieval.handler({"pathParameters": {"order_id": key}}, ctx)["statusCode"]
            == status
        )
    output = capsys.readouterr().out
    assert "secret" not in output and "private" not in output


@pytest.fixture
def record(order, sdk):
    result = producer.handler({"body": json.dumps(order)}, ctx)
    assert result["statusCode"] == 202
    body = sdk.send_message.call_args.kwargs["MessageBody"]
    assert (
        json.loads(body)["correlation_id"]
        == json.loads(result["body"])["correlation_id"]
    )
    return dict(messageId="one", body=body)


def test_batch(record, sdk):
    invalid = dict(messageId="bad", body="{}")
    assert worker.handler({"Records": [invalid, record]}, ctx) == {
        "batchItemFailures": [{"itemIdentifier": "bad"}]
    }
    args = sdk.put_item.call_args.kwargs
    assert args["ConditionExpression"] == "attribute_not_exists(order_id)"
    assert args["Item"]["total_amount"] == {"S": "6.30"}
    sdk.get_item.return_value = {"Item": args["Item"]}
    data = json.loads(
        retrieval.handler({"pathParameters": {"order_id": "abc"}}, ctx)["body"]
    )
    assert data["quantity"] == 3 and data["unit_price"] == "2.10"


def error(code):
    return ClientError({"Error": {"Code": code}}, "PutItem")


def test_crash(record, sdk, monkeypatch, capsys):
    event = {"Records": [record]}

    def crash(item):
        storage.persist(item)
        raise SystemExit

    with monkeypatch.context() as patch:
        patch.setattr(worker, "persist", crash)
        with pytest.raises(SystemExit):
            worker.handler(event, ctx)
    item = sdk.put_item.call_args.kwargs["Item"]
    sdk.get_item.return_value = {"Item": item}
    sdk.put_item.side_effect = error("ConditionalCheckFailedException")
    assert worker.handler(event, ctx)["batchItemFailures"] == []
    assert sdk.get_item.call_args.kwargs["ConsistentRead"]
    assert "Duplicate" in capsys.readouterr().out
    item["payload_hash"] = {"S": "different"}
    assert worker.handler(event, ctx)["batchItemFailures"]
    assert "Conflict" in capsys.readouterr().out


def test_failure(record, sdk):
    sdk.put_item.side_effect = [error("Throttled"), RuntimeError(), None]
    for failed in (True, True, False):
        assert (
            bool(worker.handler({"Records": [record]}, ctx)["batchItemFailures"])
            == failed
        )


def test_safety(monkeypatch):
    monkeypatch.delenv("LOCAL_ENDPOINT")
    monkeypatch.delenv("MODE", raising=False)
    common.client.cache_clear()
    with pytest.raises(RuntimeError):
        common.client("sqs")
    monkeypatch.setenv("LOCAL_ENDPOINT", "https://example.org")
    with pytest.raises(RuntimeError):
        common.client("sqs")
