# CloudQueue interview rehearsal • Windows

## Quick start

Open Docker Desktop, wait for the engine, then double-click Demo-CloudQueue.cmd in the repository folder. It stays open at the end. [Recorded output](local-demo.txt) is available if you cannot run Docker. For the full interview use the steps below.

## Starting from a closed laptop

1. Sign in to Windows. Plug in the charger. Open **Docker Desktop** from Start and wait until the engine is running. No AWS login is needed. Close billing pages, chat, email and credential windows before sharing your screen.
2. Open **Windows PowerShell** as your normal user. These commands use the existing environment. No activation or administrator privilege is needed.
```powershell
Set-Location "$HOME\OneDrive\Desktop\CloudQueue"
docker info --format '{{.ServerVersion}}'
docker image inspect cloudqueue-local --format '{{.Id}}'
.\.venv\Scripts\python.exe --version
explorer.exe .
```
3. In your editor open README.md in Markdown preview, src/producer.py, src/worker.py, src/storage.py, template.yaml, docs/live-verification.md and docs/benchmark-results.md. In a browser open [Actions](https://github.com/aks171105/CloudQueue/actions) if online. Keep the local evidence and this guide as backups.
4. Before the meeting rehearse the demo once, then leave the containers warm. Run the same command again in the meeting. It generates a fresh order each time. Zoom in and share only the terminal or editor window.

## Minute 0–1 • Describe the problem

> Imagine a burst of orders while the database slows down. I wanted callers to know quickly whether their request was accepted. The producer validates the input, sends it to SQS and returns 202. A worker writes the order asynchronously. The hard part is making a retry safe if the worker crashes just after the write.

Point at the README diagram. Explain that the real deployment used IAM-protected API Gateway and an SQS Lambda mapping. Today's reproducible demo uses local HTTP, a polling adapter and Moto with the same Python handlers. The AWS deployment evidence is saved separately.

## Minute 1–3 • Demonstrate behavior

```powershell
.\.venv\Scripts\python.exe scripts\demo.py
```

- **400** rejects zero quantity. Nothing is published.
- **202** follows SQS confirmation. Point to order_id and correlation_id. A GET can briefly return 404 while processing continues.
- **200** returns PROCESSED. Two books at INR 499.00 total INR 998.00. Show the original correlation ID.
- **Second 202** has a new correlation ID. The script waits for the worker's Duplicate log and compares the entire persisted response with the first one.
- Copy the final Trace command printed by the script. It filters local logs to just this order. Show Accepted, Processed and Duplicate. If the interviewer wants a manual API call, use the README PowerShell example and resubmit the same body without regenerating the key.

## Minute 3–5 • Explain one decision in code

Open storage.persist. Point to attribute_not_exists(order_id). Two workers can both pass a preliminary read, but only one conditional insert can win. On condition failure a consistent read distinguishes identical business fields from changed content. The first row survives. A crash before acknowledgement causes safe replay. This protects one stored effect. Payment, email or inventory would need their own idempotency.

Show common.digest and the normalized two-decimal price. Then show worker.handler returning only failed IDs and template.yaml's ReportBatchItemFailures. The visibility timeout is six times the 15-second worker timeout with zero batch window. Five unsuccessful receives allow SQS to redrive the message. No production HTTP fault endpoint exists.

## Minute 5–7 • Run a failure drill

```powershell
.\.venv\Scripts\python.exe -m pytest tests/integration/test_queue.py -vs --tb=short
```

During the roughly 15-second wait explain how the test temporarily points the worker at a missing table, restores it, delivers duplicates and waits for Moto redrive. Identify the two dead letters and the four concurrent writers. Local visibility is three seconds. Open your local copy of docs/live-verification.md if available to compare with real timing. Do not claim a local poller proves Lambda behavior.

## Minute 7–9 • Quality and operations

```powershell
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
.\.venv\Scripts\python.exe -m pytest tests/unit -q --cov=src --cov-report=term-missing --cov-report=html
Start-Process .\htmlcov\index.html
.\.venv\Scripts\python.exe -m pytest tests/end_to_end -q
```

Explain that 154 of 161 executable statements is 95.65% (96% rounded). Tests cover all five src modules. Open the GitHub CI and Deploy histories from the Actions tab. Walk through CI, restricted OIDC, temporary credentials, SAM update and signed smoke verification. Show the CloudWatch definitions and the DLQ procedure in docs/runbook.md. Never click Run workflow during the interview.

## Minute 9–10 • Present measured performance

Open [results](benchmark-results.md) and the 231215-10.final.json file. At ten users 372 accepted orders produced 372 verified rows. POST throughput was 20.29 requests/s at p99 77 ms. Completion p99 was about 201 ms. At 25 users the producer accepted work faster than the worker could drain it. Completion p99 reached 14.49 seconds. Explain that this local result measures a bottleneck in the combined adapter and emulator. It does not predict AWS capacity.

If requested, run a short fresh local test in a second PowerShell window from the project directory. Use timestamped output, keep original evidence intact and report new numbers separately.
```powershell
$env:RUN="benchmarks/raw/$(Get-Date -Format yyyyMMdd-HHmmss)-interview"
.\.venv\Scripts\locust.exe -f load_tests/locustfile.py --headless -u 5 -r 2 -t 15s --stop-timeout 6 --only-summary --csv $env:RUN
.\.venv\Scripts\python.exe load_tests/check.py
Get-Content "$env:RUN.final.json"
```

## If you only have two minutes

Run scripts/demo.py. Show the conditional write, the two latency measurements and the deployment evidence. Finish with the lesson that fast API acceptance can hide a backlog.

## Fallback and shutdown

- Docker unavailable? Run unit tests, open benchmarks/raw/integration.txt, the saved AWS evidence and the Locust summaries. Describe them as earlier runs.
- Missing image? While online before the meeting run docker compose build moto. Keep cloudqueue-local cached. Avoid Docker prune. If the environment is missing, use the README setup with Python 3.12.
- Ports busy? Check docker compose ps and docker compose logs --tail 30 api. Do not stop unrelated services. If Moto alone restarted, restart the adapter using docker compose restart api.
- No internet or AWS credits? The prepared local image, .venv, code, evidence and tests work without an AWS session.
- Finish with `docker compose stop`. This stops only the local demo services. Moto data is temporary. Leave the image and virtual environment installed.
