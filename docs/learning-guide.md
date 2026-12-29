# Learn by following one order

1. Start the local stack and submit the README example. Save the correlation ID.
2. Read producer.handler and find the line that must succeed before 202.
3. Follow local.tick into worker.decode. Compare the queue envelope with the public response.
4. Submit the same order twice and find Duplicate in docker compose logs api.
5. Read storage.persist and predict what a changed quantity does. Run the failure lab to test the prediction.
6. Compare the two latency tables in benchmark-results.md. Explain why a fast acceptance can still hide a queue.

## From an HTTP call to an event

A REST API gives a resource a URL. POST creates work at /orders and GET reads a specific resource. API Gateway is the front door. It checks permission and creates a Python event for Lambda, the service that runs our code on demand. Serverless means AWS operates the underlying servers. A fresh execution environment can spend extra time importing Python modules. That delay is a cold start. Reusing the Boto3 client helps later calls.

The synchronous part is everything the client waits for. In producer.py that ends after SQS confirms the send. The asynchronous part runs independently. An event-driven design starts the next step when a message arrives. A 202 response is evidence of handoff. Try reading immediately and imagine the worker has not started yet. Even a perfect database read must return no row.

## The queue as a failure boundary

SQS stores work while a consumer is busy. A Standard queue can deliver out of order and at least once, which means duplicates are possible. FIFO can order a message group, useful for sequences such as address changes. These independent inserts need no group ordering.

A receive hides work during its visibility timeout. If the worker fails before acknowledgement, SQS can make it visible for a retry. Retention is the longer lifetime before expiry. Five unsuccessful receives in the cloud configuration lead to redrive into a dead-letter queue for investigation. Locally we shorten this to three receives and three seconds of invisibility.

Read worker.handler with two records, one valid and one broken. Partial batch failure reporting lists only the broken ID. This is fault tolerance in a small example. One bad message does not prevent its neighbor from succeeding. A whole-function crash can still replay both.

## A race you can reproduce

DynamoDB stores items using a partition key, here the order ID. Suppose two workers both read an empty table and then insert. The last writer could replace the first. That timing-dependent outcome is a race condition. A conditional write makes the absence check and insertion one atomic operation. Run test_race to see four writers compete.

Idempotency means repeating a request preserves its effect. storage.py compares the saved hash after a failed condition. Canonical JSON sorts fields and normalizes prices so key order and harmless decimal formatting differences disappear. A different quantity still changes the hash. A strongly consistent read sees a completed write. An eventually consistent read can briefly return stale information. Neither read can predict a queued write.

## Connecting code to infrastructure

Docker packages Python and libraries in an image. Compose starts containers from that image, connects them by service name and waits for health checks. Inspect local.tick to see the work a real Lambda mapping would coordinate. The local thread cannot demonstrate cloud concurrency or permission enforcement.

Infrastructure as code means the environment is specified in reviewable files. SAM provides concise definitions for serverless resources. CloudFormation expands and manages those resources as a stack. Find Producer in template.yaml and read its policy. IAM is the AWS identity and permissions system. Granting only SendMessage on one queue demonstrates least privilege for that business operation.

## Checking a revision

pytest runs functions with assertions. A unit test can tell a mock SDK to throw an error. Integration tests send requests to another process. The end-to-end test starts at HTTP and waits for storage to become visible. Coverage measures which statements ran. A missing assertion can let a bug through even when every line ran. Ruff spots common mistakes and enforces formatting.

Continuous integration runs these checks on changes. GitHub Actions executes the workflow on a hosted machine. Continuous delivery prepares a repeatable deployment. Automatic deployment here needs explicit enablement. OIDC lets AWS verify the GitHub job identity and issue temporary credentials. A protected environment controls who may release the revision.

## Reading evidence

Load testing uses simulated users to repeat requests. Throughput is completed requests divided by elapsed time. Sort durations from shortest to longest. Median is the midpoint, p95 covers about 95 in 100 requests and p99 about 99 in 100. In the ten-user run the API p99 was 77 ms. The same orders took about 201 ms at p99 to finish writing. Compare the 25-user case to see how queue delay grows.

CloudWatch collects cloud logs and metrics. Structured logging gives each event named JSON fields. Search by correlation_id to connect a submission to a worker attempt, then by message_id to find retries. Look for rising oldest-message age even if HTTP latency seems healthy. A runbook turns these signals into diagnostic steps, safe mitigations and checks for recovery. Practice incident 3 using the local benchmark data before touching any AWS resource.
