"""Offline order processing demo. Requires the project's cached Docker image."""

import json
import subprocess
import time
import uuid

import requests


def compose(*args: str) -> str:
    return subprocess.check_output(["docker", "compose", *args], text=True, timeout=90)


def main() -> None:
    print("CloudQueue | Local Docker + Moto | No AWS credentials needed", flush=True)
    compose("up", "--no-build", "--pull", "never", "--wait", "--wait-timeout", "60")
    client = requests.Session()
    client.trust_env = False
    url = "http://127.0.0.1:8080/orders"
    key = "demo-" + uuid.uuid4().hex[:12]
    order = dict(
        order_id=key,
        customer_id="demo",
        product_id="book",
        quantity=2,
        unit_price="499.00",
        currency="INR",
    )

    def submit(data: dict, status: int) -> dict:
        result = client.post(url, json=data, timeout=5, allow_redirects=False)
        print(f"POST quantity={data['quantity']} -> {result.status_code}", result.text)
        if result.status_code != status:
            raise RuntimeError("Unexpected submission status")
        return result.json()

    def fetch() -> dict:
        for _ in range(40):
            result = client.get(f"{url}/{key}", timeout=3, allow_redirects=False)
            if result.status_code == 200:
                return result.json()
            if result.status_code != 404:
                raise RuntimeError(f"GET returned {result.status_code}")
            time.sleep(0.25)
        raise TimeoutError("Order missing. Inspect docker compose logs api")

    submit(order | {"quantity": 0}, 400)
    first = submit(order, 202)
    saved = fetch()
    print("GET -> 200", json.dumps(saved, indent=2))
    if (
        saved["correlation_id"] != first["correlation_id"]
        or saved["total_amount"] != "998.00"
        or saved["status"] != "PROCESSED"
    ):
        raise RuntimeError("Unexpected persisted order")
    second = submit(order, 202)
    for _ in range(20):
        logs = compose("logs", "--no-log-prefix", "--tail", "100", "api")
        if any(
            second["correlation_id"] in line and '"Duplicate"' in line
            for line in logs.splitlines()
        ):
            break
        time.sleep(0.5)
    else:
        raise TimeoutError("No worker duplicate event")
    if fetch() != saved:
        raise RuntimeError("Original order changed")
    print("PASS | Worker logged Duplicate. GET returned the unchanged original order.")
    print(f"Trace: docker compose logs api | Select-String {key}")


if __name__ == "__main__":
    main()
