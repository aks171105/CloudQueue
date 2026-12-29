# Reproduction and failure lab

Run from the root after README setup. The first group needs no Docker or credentials.

```powershell
.venv/scripts/python -m pytest tests/unit -q --cov=src --cov-report=term-missing --cov-report=xml --cov-report=html
.venv/scripts/ruff check .
.venv/scripts/ruff format --check .
sam validate --lint --region us-east-1
sam build
docker compose build moto
docker compose up --no-build --wait
.venv/scripts/python -m pytest tests/integration tests/end_to_end -vs --tb=short
docker compose down
```

On 2026-12-29 all 20 mocked tests passed, zero failed or skipped. Coverage counts all five modules in src, 154 of 161 executable statements (95.65%, terminal 96%). See [XML](../coverage.xml) with the machine path normalized or open htmlcov/index.html after running. The adapter, templates, workflow, tests, scripts and load client are outside this measurement.

Two integration cases and one HTTP case passed with no failures or skips. See [trace](../benchmarks/raw/integration.txt). In test_redrive a random table and queue pair isolate each run. The first receive temporarily points the worker to a missing table. A malformed body fails alongside it. Restore the table and wait 3.3 seconds. Only the malformed body remains after the healthy record writes. Submit the same order and then a changed quantity. Follow message_id and receive_count through three attempts and match both failed IDs at the DLQ. The scan must still find one unchanged row. test_race issues four competing conditional writes. test_crash in the unit suite simulates process exit between successful write and acknowledgement. No public fault switches exist.

The HTTP test submits a fresh ID and verifies the resulting total and correlation via GET. Moto state lives only in its container process. Stop the project when finished to discard test data. AWS smoke is separate and requires approval.
