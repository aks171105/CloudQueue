# CloudQueue interview practice

Trace each answer through src/producer.py, src/worker.py, src/storage.py, template.yaml or the corresponding test before practicing aloud.

## The request path

1. **Why use serverless computing here?** AWS manages the servers. Lambda runs Python handlers in response to requests or queue events, so no dedicated application host needs provisioning.
2. **What does API Gateway do?** It checks IAM authorization and translates a REST request into a Lambda proxy event.
3. **What is REST in this project?** The orders collection accepts POST. GET reads one resource identified by its path.
4. **Which part is synchronous?** The caller waits for validation and SQS send confirmation.
5. **Which part is asynchronous?** A worker can write the order after the HTTP response returns.
6. **Why choose event-driven processing?** A queue separates arrival rate from processing rate and buffers a temporary slowdown.
7. **Why avoid directly invoking the worker?** SQS provides visible backlog, retention, redelivery and redrive controls.
8. **What does 202 mean?** The queue accepted the message. The database may still be empty.
9. **Why can GET return 404 immediately?** A strongly consistent read cannot see a future write.
10. **Why omit a pending state?** No durable pending record exists in this design.
11. **What if SendMessage times out?** Return 503 and retry with the same order ID because delivery may already have occurred.
12. **What is a proxy response?** A statusCode, headers and serialized body that Gateway translates to HTTP.

## Validation and messages

13. **Why use Decimal?** It computes 2.10 times three as exactly 6.30 without binary rounding.
14. **Why reject floating point JSON prices?** A decimal string preserves the intended representation across clients.
15. **Why normalize the price?** 2.1 and 2.10 should compare as the same monetary value.
16. **Why reject unknown fields?** Silently dropping data can make distinct requests appear identical.
17. **Why reject duplicate JSON keys?** Different parsers may disagree about which value wins.
18. **Why reject boolean quantity?** Python treats bool as an integer subtype. A strict type check excludes it.
19. **Why cap body length?** Bound parser work before decoding untrusted input.
20. **Why version messages?** A worker can reject incompatible envelopes during schema changes.
21. **Why validate again in the worker?** Queued data can outlive an API version or arrive from another authorized writer.
22. **What is a correlation ID?** A UUID carried from producer to storage to connect logs for one submission.
23. **How is request ID different?** It names an invocation. A single worker invocation can handle several correlation IDs.
24. **Why hash only business fields?** Timestamps and request IDs change on retries.

## Queues and failures

25. **What is SQS?** A managed message queue that keeps work until deletion or expiry.
26. **Why Standard over FIFO?** Independent keys can progress without a required group order.
27. **What would FIFO add?** Ordering within groups and bounded send deduplication.
28. **What does at least once mean?** Consumers must handle delivery of the same work more than once.
29. **What is visibility timeout?** Receiving hides a message temporarily while a consumer processes it.
30. **Why 90 seconds?** Six times the worker timeout leaves room for throttling retries with a zero batching window.
31. **How does a retry start?** An undeleted message becomes visible again and a poller receives it.
32. **What is retention?** An upper bound on how long SQS keeps a message, including unattended work.
33. **Why retain dead letters longer?** Operators need investigation time after source retries consume part of the lifetime.
34. **What is a poison message?** An input such as malformed JSON that cannot succeed unchanged.
35. **What moves a message to the DLQ?** The source queue redrive policy after repeated unsuccessful receives.
36. **What does partial batch failure mean?** Return only failed message IDs so successful peers can be acknowledged.
37. **What if the handler times out?** The whole batch can return, including previously written records.
38. **Who deletes messages?** The Lambda event mapping in AWS and local.tick in the emulator.
39. **How is fault tolerance limited?** Buffering and retries help temporary faults but prolonged outages can exceed retention.

## Persistence and concurrency

40. **Why DynamoDB?** A managed key-value table supports atomic condition checks and direct lookups without a SQL server.
41. **What is a partition key?** The unique table key here is order_id. DynamoDB uses it to locate the item.
42. **What is idempotency?** Processing the same business request again preserves the original stored effect.
43. **What race does read-then-write allow?** Two workers can both observe absence and then overwrite each other.
44. **What prevents that race?** storage.persist sends attribute_not_exists(order_id) as part of PutItem.
45. **What happens with concurrent identical messages?** One insert succeeds. Others compare with the winning record.
46. **What if concurrent payloads differ?** The first successful write wins. Later differing hashes produce Conflict.
47. **Why a strongly consistent read?** After losing the condition check the worker needs the committed winning row.
48. **What is eventual consistency?** An ordinary read can briefly reflect older data after a completed write.
49. **What if the winning row disappears?** The worker signals failure instead of inferring a safe duplicate.
50. **What if Lambda crashes after writing?** Redelivery encounters the existing hash and succeeds without replacing metadata.
51. **What happens during a database outage?** Affected records return as failures and can reach the DLQ if the outage persists.
52. **Is delivery exactly once?** No. The single conditional insertion is protected only while its row remains.
53. **Does this prevent double charging?** No payment exists here. Another side effect would need its own durable protection.
54. **Why on-demand billing?** The demonstration lacks a stable rate for provisioned capacity planning.
55. **What is a hot key?** Many operations targeting one partition key can concentrate demand and throttle work.
56. **How would you handle higher traffic?** Measure queue age, write capacity and throttling before testing a larger concurrency cap.

## Delivery and security

57. **Why Docker?** A container pins the runtime and isolates emulator dependencies from Windows.
58. **Why Docker Compose?** It connects Moto and the adapter and waits for the emulator health check.
59. **Why use dummy keys?** The emulator accepts local signatures without exposing cloud credentials.
60. **What does SAM describe?** Functions and events in template.yaml expand into CloudFormation resources.
61. **What is infrastructure as code?** Versioning resource definitions enables review and repeatable changes.
62. **What does CloudFormation do?** It tracks stack resources, applies changes and can roll back unsuccessful updates.
63. **Why share a CodeUri?** Each built function gets common.py, storage.py and packaged SDK dependencies.
64. **What is IAM?** AWS policies decide which actions a principal may perform on resources.
65. **How is least privilege applied?** Separate roles restrict the reader to GetItem and producer to SendMessage.
66. **How does SigV4 help?** AWS verifies signed requests against an authorized identity.
67. **What is continuous integration?** GitHub Actions runs repeatable checks when code changes.
68. **How does continuous deployment work here?** An enabled main revision must pass reusable CI before the protected deploy job can run.
69. **Why OIDC?** A GitHub identity token can obtain short-lived AWS credentials without storing access keys.
70. **Why protect the environment?** It limits which revisions and reviewers can authorize access to the deploy role.
71. **Why pin action SHAs?** A mutable release label could later point at different code.

## Measurement and operations

72. **What is pytest?** A runner that discovers test functions and supplies reusable fixtures.
73. **How do unit tests isolate AWS?** Mocks control SDK responses and failures without a service endpoint.
74. **How do integration tests differ?** Real HTTP calls exercise Moto queue and table state.
75. **What does the end-to-end test add?** It crosses the loopback API and waits for a matching persisted order.
76. **How is coverage measured?** pytest-cov counts executed statements throughout src during unit tests.
77. **Does high coverage prove correctness?** Coverage only shows executed code. Assertions and realistic failure cases still matter.
78. **What is Ruff?** It checks Python style and common mistakes and formats code consistently.
79. **What is load testing?** Locust users repeatedly submit unique orders under controlled concurrency.
80. **How was throughput measured?** Locust divides completed requests by the measured reporting interval.
81. **What is the median?** The middle latency after sorting observations.
82. **What does p95 mean?** Roughly 95 percent of requests completed within that latency.
83. **What does p99 mean?** The tail threshold covering about 99 percent of observed requests.
84. **Is acceptance latency completion latency?** No. Worker completion also includes queue delay and the database operation.
85. **What is a cold start?** Lambda can spend extra time initializing a fresh environment before the handler runs.
86. **How would you monitor a backlog?** Compare oldest age, visible messages and deletes against sends.
87. **What is CloudWatch?** AWS collects metrics and logs and can evaluate thresholds for alarms.
88. **Why structured logging?** JSON fields allow queries by operation, message or correlation ID.
89. **Why can Lambda Errors miss a failure?** Returning a partial failure list is a successful function invocation.
90. **What is a runbook?** A guide linking symptoms to safe diagnostics, mitigation, verification and escalation.
91. **How would you investigate an incident?** Confirm scope and revision, correlate metrics and logs, mitigate, then verify recovery.
92. **What are the main limitations?** Local polling omits AWS scaling, auth enforcement, cold starts and live monitoring behavior.
