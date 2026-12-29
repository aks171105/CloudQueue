# CloudQueue — Serverless Order Processing Service

[![CI](https://github.com/aks171105/CloudQueue/actions/workflows/ci.yml/badge.svg)](https://github.com/aks171105/CloudQueue/actions/workflows/ci.yml)

An educational Python backend for accepting orders while a queue absorbs bursts and database retries. It returns 202 after SQS confirms publication. A worker calculates the total and inserts each order once. Clients retrieve the first successfully stored version.

**Verified locally, on GitHub Actions and in an AWS development environment.** 20 mocked tests, two Moto integration tests and one HTTP end-to-end test passed. Unit statement coverage was 95.65%. At ten simulated users the local POST endpoint handled **20.29 requests/s at 77 ms p99**, with zero failures and 372 confirmed rows. Completion p99 was about 201 ms. The [deployment workflow](https://github.com/aks171105/CloudQueue/actions/workflows/deploy.yml) passed its signed smoke test. Detailed cloud traces are kept privately. [Measurements](docs/benchmark-results.md) · [Audit](PROJECT_AUDIT.md)

```mermaid
flowchart LR
  C[Client] --> G[API Gateway REST]
  G -->|POST| P[Producer Lambda] --> Q[SQS Standard]
  Q --> W[Worker Lambda] -->|conditional insert| D[(DynamoDB)]
  Q -->|repeated failure| L[Dead-letter queue]
  G -->|GET| R[Retrieval Lambda] --> D
```

**Current status** — AWS resources were removed after verification. CI remains active. Cloud deployment is disabled. The local demo works independently of AWS credits.

## Interview demo

On the prepared Windows laptop, open Docker Desktop and double-click **Demo-CloudQueue.cmd**. See the [cold-start walkthrough](docs/interviewer-demo.md) and [recorded local output](docs/local-demo.txt). With Docker Desktop running, the cached image and prepared virtual environment, run the following from the repository root.

```powershell
.\.venv\Scripts\python.exe scripts\demo.py
```

## Run on Windows

Use Python 3.12, Git, PowerShell 7 and running Docker Desktop with Linux containers. SAM CLI is needed for infrastructure checks. No AWS account is needed locally. In a new checkout run the following from the root. Skip environment creation and installation if using the prepared workspace.

```powershell
python -m venv .venv
.venv/scripts/python -m pip install -r requirements-dev.txt
docker compose build moto
docker compose up --no-build --wait
docker compose ps
```

Both services share one image. Wait for healthy status. Moto provides in-memory SQS and DynamoDB. A local HTTP server and polling thread call the real handlers in place of API Gateway and Lambda. [Setup and emulator limits](docs/local-setup.md)

## Try an order

```powershell
$base='http://127.0.0.1:8080'
$order=@{order_id="order-$([guid]::NewGuid())"; customer_id='customer-001'; product_id='product-101'; quantity=2; unit_price='499.00'; currency='INR'}
$result=Invoke-RestMethod "$base/orders" -Method Post -ContentType application/json -Body ($order | ConvertTo-Json)
$result
Start-Sleep -Seconds 1
Invoke-RestMethod "$base/orders/$($order.order_id)"
```

Expect ACCEPTED with a correlation ID, then PROCESSED with total_amount "998.00". A temporary 404 is possible before persistence. Retry the GET. An invalid POST returns 400 and an unconfirmed send returns 503. See [JSON examples and limits](docs/api-reference.md).

Repeat the same POST and inspect `docker compose logs --tail 20 api`. The producer validates, normalizes price and hashes the business fields. A failed conditional insert triggers a consistent read. Matching hashes count as successful duplicates. A changed quantity with the same key preserves the original row and eventually reaches the DLQ. The worker reports failed IDs only. Repeated delivery after a crash remains safe for this write. [Seven architecture diagrams](docs/architecture.md)

## Test, measure and clean up

```powershell
.venv/scripts/ruff check .
.venv/scripts/ruff format --check .
.venv/scripts/python -m pytest tests/unit --cov=src --cov-report=term-missing --cov-report=xml --cov-report=html
.venv/scripts/python -m pytest tests/integration tests/end_to_end -vs
sam validate --lint --region us-east-1
sam build
./scripts/benchmark.ps1
docker compose down
```

Use [testing](docs/testing.md) for failure injection and [Locust](load_tests/README.md) for traffic settings. If startup fails, check ports 5000 and 8080 and run `docker compose logs --tail 40`. If acceptance succeeds but reads keep failing, trace the correlation ID in the worker logs. GET /health checks only the local API. Compose down removes this project's containers and network. Emulator data is temporary.

## Code and operations

| Location | Purpose |
|---|---|
| src/ | Python 3.12 Lambda handlers, validation, structured JSON logs, Boto3 clients and persistence |
| template.yaml | SAM and CloudFormation resources, scoped IAM, seven-day logs, dashboard and alarms |
| local.py, Dockerfile, docker-compose.yml | Reproducible loopback adapter and Moto Server |
| tests/, coverage.xml | pytest unit, failure, concurrency and HTTP checks with pytest-cov evidence |
| load_tests/, scripts/, benchmarks/raw/ | Locust workloads, signed smoke, PowerShell driver and measurements |
| .github/workflows/ | Ruff, pytest, Docker and SAM verification on pushes and pull requests, protected deployment path |
| docs/ | Design, practice, deployment and incident response |

GitHub Actions verifies revisions and uploads test and coverage reports. The disabled deploy workflow rechecks main, requests short-lived credentials via OIDC, deploys with SAM and runs a signed smoke test. Follow the [cost gate](docs/cost-management.md), [security controls](docs/security.md) and [deployment and cleanup guide](docs/aws-deployment.md) before considering AWS. Never expose the local emulator to an untrusted network.

Use [CloudWatch guidance](docs/monitoring.md) to interpret queue age, service alarms and partial failures. The [on-call runbook](docs/runbook.md) covers nine incident types. Start learning with the [guided walkthrough](docs/learning-guide.md), [92 interview questions](docs/interview-questions.md) and [resume evidence](docs/resume-evidence.md).
