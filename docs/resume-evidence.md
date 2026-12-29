# Defensible project wording

- Deployed and verified an event-driven order service using Python and AWS SAM with conditional DynamoDB writes, SQS retries and a dead-letter queue. Locally benchmarked 20.29 POST requests/s at 77 ms p99 acceptance latency with 10 users and zero failures.
- Verified GitHub Actions CI with Ruff, Docker integration tests and 95.65% unit statement coverage. Verified a manually triggered GitHub OIDC release to AWS, configured a CloudWatch dashboard and nine alarms, and documented nine incident scenarios.

Use [audit mapping](../PROJECT_AUDIT.md), [worker](../src/worker.py), [storage](../src/storage.py), [failure trace](../benchmarks/raw/integration.txt), [Locust summary](../benchmarks/raw/20261229-231215-10.final.json), [GET checks](../benchmarks/raw/20261229-231215-10.json), [coverage](../coverage.xml), [hosted CI](https://github.com/aks171105/CloudQueue/actions/runs/52578115951), [deploy workflow](../.github/workflows/deploy.yml), [template](../template.yaml) and [runbook](runbook.md).

Keep the local qualifier. The 77 ms figure measures queue acceptance. Worker completion p99 was about 201 ms. See the [Deploy workflow history](https://github.com/aks171105/CloudQueue/actions/workflows/deploy.yml). Detailed AWS records are private. The deployment required manual dispatch. Do not claim production incident experience.
