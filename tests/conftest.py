import pytest


@pytest.fixture(autouse=True)
def safe(monkeypatch):
    monkeypatch.setenv("LOCAL_ENDPOINT", "http://127.0.0.1:5000")
    monkeypatch.setenv("TABLE", "Orders")
    monkeypatch.setenv("QUEUE_URL", "http://127.0.0.1:5000/test")
    yield


@pytest.fixture
def order():
    return dict(
        order_id="abc",
        customer_id="private",
        product_id="p",
        quantity=3,
        unit_price="2.1",
        currency="INR",
    )
