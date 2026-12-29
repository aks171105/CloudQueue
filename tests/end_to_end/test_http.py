import time
import uuid

import requests


def test_http(order):
    url = "http://127.0.0.1:8080/orders"
    key = uuid.uuid4().hex
    sent = requests.post(url, json=order | {"order_id": key}, timeout=5)
    assert sent.status_code == 202
    for _ in range(30):
        got = requests.get(url + "/" + key, timeout=3)
        if got.status_code == 200:
            assert got.json()["correlation_id"] == sent.json()["correlation_id"]
            assert got.json()["total_amount"] == "6.30"
            return
        assert got.status_code == 404
        time.sleep(0.25)
    raise AssertionError("Persistence timeout")
