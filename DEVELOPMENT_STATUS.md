# Development journal • 29 December 2026

The workspace started empty. Each row records the implemented phase, evidence and remaining work. Detailed commands and limitations are in [testing](docs/testing.md) and [audit](PROJECT_AUDIT.md).

Phase | Status | Change and execution | Outcome or next gate
---|---|---|---
1 Environment | LOCALLY VERIFIED | python -V, git --version, gh --version, aws --version, sam --version, docker compose version, docker info, git init -b main, python -m venv .venv, .venv/scripts/python -m pip install -q -r requirements-dev.txt | Git, Docker and pip needed access outside sandbox. No software reinstall. Local commits use Codex authorship because Git identity was unset.
2 Submission | UNIT TESTED | src/common.py and producer.py validate exact JSON and publish with Boto3 | Rejected orders never send. Verified in phase 6.
3 Storage | INTEGRATION TESTED | src/worker.py, storage.py and retrieval.py conditional writes and consistent GET | Race and HTTP tests passed in phase 6.
4 Reliability | INTEGRATION TESTED | tests/integration/test_queue.py and tests/unit/test_handlers.py exercise partial results and replay | Two messages redriven by Moto. Crash test mocked.
5 Infrastructure | LOCALLY VERIFIED | docker compose build moto, docker compose up -d --no-build --wait, docker compose ps, sam validate --lint, sam build | Removed internal network after unreachable ports. Retried SAM with metadata and package access. Packaging succeeded.
6 Quality | UNIT TESTED and INTEGRATION TESTED | .venv/scripts/python -m pytest tests/unit -q --cov=src --cov-report=term-missing --cov-report=xml --cov-report=html and pytest tests/integration tests/end_to_end -vs --tb=short | 20 + 3 passed. Ruff formatting and import fixes applied. 95.65% unit coverage.
7 Performance | LOCALLY VERIFIED | ./scripts/benchmark.ps1 twice and .venv/scripts/python load_tests/completion.py | Added final counters after periodic CSV lag. 372 confirmed at ten users. Saturation at 25. docker compose stop completed.
8 Operations | IMPLEMENTED | template.yaml validated, docs/monitoring.md and docs/runbook.md written | Dashboard inspected. DLQ alarm observed during a controlled AWS drill.
9 Workflows | IMPLEMENTED | .github/workflows, scripts/smoke.py and load_tests/cloud.py. git ls-remote and gh api verified pins | Signed smoke verified. Cloud load client intentionally unused.
10 Publication | IMPLEMENTED and hosted CI verified | Approved gh repo create aks171105/CloudQueue --public --source=. --remote=origin --push, git push, gh run view, gh run download | First run superseded by import fix. Verified reports and updated deprecated action runtimes. Two successful runs linked in audit.
11 AWS | LIVE AWS VERIFIED | CLI release and signed functional checks | OIDC release, five receives, redrive and DLQ alarm verified. Load testing local by request.
12 Documentation | IMPLEMENTED | README, docs, PROJECT_AUDIT.md, coverage and benchmark evidence | .venv/scripts/ruff check . and .venv/scripts/ruff format --check . passed. Local work complete.

## Closeout

Phase 11 LIVE AWS VERIFIED • Hosted OIDC deployment, signed smoke, worker processing, duplicate handling, actual SQS redrive and DLQ alarm captured. Approved teardown verified DELETE_COMPLETE and zero remaining project resources. Cloud load testing excluded by request.

Phase 12 LOCALLY VERIFIED • Re-ran 20 unit tests and three Docker-backed tests, Ruff, the offline demo and its Windows launcher. Saved private release and AWS records and [interviewer guide](docs/interviewer-demo.md). GitHub deployments disabled after verification.
