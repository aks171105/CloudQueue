# Defensible project wording

- Built an event-driven order service using Python and AWS SAM with conditional DynamoDB writes, SQS retries and a dead-letter queue. Locally benchmarked 20.29 POST requests/s at 77 ms p99 acceptance latency with 10 users and zero failures.
- Verified GitHub Actions CI with Ruff, Docker integration tests and 95.65% unit statement coverage. Implemented a gated OIDC deployment workflow, CloudWatch dashboard and alarms, and a nine-scenario runbook.

Use [audit mapping](../PROJECT_AUDIT.md), [worker](../src/worker.py), [storage](../src/storage.py), [failure trace](../benchmarks/raw/integration.txt), [Locust summary](../benchmarks/raw/20261229-231215-10.final.json), [GET checks](../benchmarks/raw/20261229-231215-10.json), [coverage](../coverage.xml), [hosted CI](https://github.com/aks171105/CloudQueue/actions/runs/52578115951), [deploy workflow](../.github/workflows/deploy.yml), [template](../template.yaml) and [runbook](runbook.md).

Keep the local qualifier. The 77 ms figure measures queue acceptance. Worker completion p99 was about 201 ms. There is no evidence of AWS operation, live monitoring, actual on-call response or successful cloud deployment.
