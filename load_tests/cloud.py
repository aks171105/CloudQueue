"""Approval-only, single-process signed probe. No distributed workers."""

import json
import os
import re
import uuid

import boto3
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
from locust import HttpUser, constant, events, task


@events.test_start.add_listener
def gate(environment, **kwargs):
    global remaining, session
    from locust.runners import LocalRunner

    remaining = 0
    if (
        not isinstance(environment.runner, LocalRunner)
        or os.getenv("APPROVED_AWS_PROBE") != "YES"
    ):
        environment.process_exit_code = 2
        environment.runner.quit()
        return
    session = boto3.Session()
    remaining = 5


class Probe(HttpUser):
    wait_time = constant(2)

    @task
    def submit(self):
        global remaining
        if remaining <= 0:
            self.environment.runner.quit()
            return
        remaining -= 1
        base = os.environ["APPROVED_ENDPOINT"]
        if self.host != base or not re.fullmatch(
            r"https://[a-z0-9]+\.execute-api\."
            + re.escape(session.region_name)
            + r"\.amazonaws\.com/dev",
            base,
        ):
            raise ValueError("Unexpected endpoint")
        body = json.dumps(
            dict(
                order_id=uuid.uuid4().hex,
                customer_id="probe",
                product_id="sample",
                quantity=1,
                unit_price="1.00",
                currency="INR",
            )
        )
        request = AWSRequest(
            method="POST",
            url=base + "/orders",
            data=body,
            headers={"Content-Type": "application/json"},
        )
        SigV4Auth(
            session.get_credentials().get_frozen_credentials(),
            "execute-api",
            session.region_name,
        ).add_auth(request)
        with self.client.post(
            "/orders",
            data=body,
            headers=dict(request.headers),
            allow_redirects=False,
            catch_response=True,
            timeout=8,
        ) as response:
            if response.status_code != 202:
                response.failure("Expected acceptance")
