import os
import time
import uuid
from pathlib import Path

from locust import HttpUser, constant, task


class Buyer(HttpUser):
    host = "http://127.0.0.1:8080"
    wait_time = constant(float(os.getenv("PAUSE", "0.45")))

    def on_start(self):
        if self.host != "http://127.0.0.1:8080":
            raise ValueError("Local only")

    @task
    def submit(self):
        key = uuid.uuid4().hex
        start = time.time()
        with self.client.post(
            "/orders",
            json=dict(
                order_id=key,
                customer_id="sample",
                product_id="book",
                quantity=2,
                unit_price="499.00",
                currency="INR",
            ),
            catch_response=True,
            timeout=5,
            allow_redirects=False,
        ) as result:
            if result.status_code != 202:
                result.failure("Expected 202")
                return
            with Path(os.environ["RUN"] + ".ids").open("a") as stream:
                stream.write(f"{key},{start},{time.time()}\n")
        if os.getenv("MIXED") == "1":
            with self.client.get(
                "/orders/" + key,
                name="/orders/{id}",
                catch_response=True,
                timeout=5,
                allow_redirects=False,
            ) as read:
                if read.status_code in (200, 404):
                    read.success()


import json

from locust import events


@events.quitting.add_listener
def save_final(environment, **kwargs):
    stats = environment.stats.total
    data = dict(
        requests=stats.num_requests,
        failures=stats.num_failures,
        rps=stats.total_rps,
        median=stats.median_response_time,
        p95=stats.get_response_time_percentile(0.95),
        p99=stats.get_response_time_percentile(0.99),
        maximum=stats.max_response_time,
        average=stats.avg_response_time,
        minimum=stats.min_response_time,
        elapsed=stats.last_request_timestamp - stats.start_time,
    )
    Path(os.environ["RUN"] + ".final.json").write_text(json.dumps(data, indent=2))
