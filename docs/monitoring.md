# Reading the CloudWatch dashboard

The Dashboard resource in template.yaml uses one-minute widgets. Find it under CloudWatch → Dashboards using the stack's physical resources. Compare REST Count, 4XXError, 5XXError and p99 Latency with average IntegrationLatency. Compare each function's Invocations, Errors, p99 Duration, ConcurrentExecutions and Throttles. Check visible, hidden and oldest messages against sends and deletes. Check the DLQ separately. Compare table throttles with operation-specific SystemErrors and SuccessfulRequestLatency for GetItem and PutItem.

Every alarm below evaluates one 60-second period, triggers at or above the indicated value and treats missing samples as not breaching. No paging actions are attached. Missing data can hide idle or broken publishers.

Alarm | Namespace / metric | Dimension | Statistic and threshold | First response
---|---|---|---|---
ApiErrors | AWS/ApiGateway 5XXError | ApiName=stack | Sum 1 | Check both HTTP handlers
WorkerErrors | AWS/Lambda Errors | FunctionName=Worker physical ID | Sum 1 | Look for timeouts or invocation failure
ProducerThrottle, WorkerThrottle, RetrievalThrottle | AWS/Lambda Throttles | FunctionName of respective function | Sum 1 | Check account headroom and input rate
Backlog | AWS/SQS ApproximateNumberOfMessagesVisible | QueueName=source name | Maximum Depth (50) | Compare sends and deletes
Oldest | AWS/SQS ApproximateAgeOfOldestMessage | QueueName=source name | Maximum Age (180 seconds) | Check stuck batches
DeadLetters | AWS/SQS ApproximateNumberOfMessagesVisible | QueueName=dead name | Maximum 1 | Inspect metadata before replay
DatabaseThrottle | AWS/DynamoDB ThrottledRequests | TableName=Orders physical ID | Sum 1 | Review hot keys and account limits

Use the three Lambda log groups together in Logs Insights over a short interval. Queries can incur scan fees. For one request replace the example UUID.

```
fields @timestamp, operation, request_id, message_id, receive_count, error, duration_ms
| filter correlation_id = "67d7342a-0886-4aba-85aa-7947e79a2e14"
| sort @timestamp asc
```

For application counts run this separately.

```
filter operation in ["Accepted","Processed","Duplicate","Conflict","Invalid","DatabaseError","Unexpected","PublishFailed","ReadFailed"]
| stats count(*) as attempts by bin(1m), operation
```

Conflict, Invalid, DatabaseError and Unexpected count failed attempts even when a partial batch returns normally. These are log-derived counts, without custom metric fees or automatic per-record paging. Correlation is unavailable for undecodable messages. Use message_id then. Do not use request identifiers as metric dimensions.
