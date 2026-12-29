# How the system fits together

## Deployment
```mermaid
flowchart LR
Client -->|SigV4| REST --> Producer --> StandardSQS --> Worker --> DynamoDB
REST --> Retrieval --> DynamoDB
StandardSQS --> DLQ
```

## Submission
```mermaid
sequenceDiagram
Client->>Producer: POST via Gateway
Producer->>Producer: Validate, normalize, hash, stamp
Producer->>Queue: SendMessage
Queue-->>Producer: MessageId
Producer-->>Client: 202 with correlation ID
```
The response waits only for queue confirmation. A client timeout or 503 can hide a successful send. Retry the same body with the same key. A new correlation ID identifies each attempt.

## Worker
```mermaid
flowchart LR
Mapping --> Batch --> Decode --> Decimal --> PutItem
PutItem --> Results
Decode -->|invalid| Results
Results -->|failed IDs only| Mapping
```
AWS owns acknowledgment. A function-wide timeout can replay the entire batch. The local adapter deletes successful receipts outside the handler.

## Concurrent deliveries
```mermaid
flowchart TD
Write -->|key absent| Stored
Write -->|condition failed| StrongRead
StrongRead -->|same hash| Acknowledge
StrongRead -->|different hash| Conflict
StrongRead -->|unavailable| Retry
```
DynamoDB on demand suits uneven traffic without choosing read and write units in advance. Provisioned capacity trades planning for predictable allocation. The string partition key order_id distributes distinct orders. Quantity and version are Numbers. Prices and totals use fixed-scale Strings for exact JSON round trips. A consistent read sees completed writes whereas an eventual read can lag. Atomic insertion gives a single business effect while the row exists. A crash after writing is safe to retry. Ordering is best effort, so the first valid writer wins even if another request arrived earlier. There is no transactional guarantee for new external effects.

## Retry
```mermaid
flowchart LR
Receive --> Invisible --> Failure --> Timeout --> Receive
Receive -->|redrive limit| Dead
Invisible --> Success --> Delete
```
Standard queues allow parallel consumption without message groups. FIFO group ordering and send deduplication would add constraints and still require safe replay. Cloud settings follow [Lambda guidance](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html). Six times 15 seconds plus zero window gives 90 seconds. Batch defaults to five, maximum two concurrent batches. Five receives precede redrive. Retention is four days at source and fourteen at destination. Invalid data and conflicts deliberately exhaust retries for inspection.

## Delivery
```mermaid
flowchart LR
Push --> CI --> Reports
ApprovedMain --> Recheck --> Environment --> OIDC --> SAM --> Smoke
```

## Operations
```mermaid
flowchart LR
Metrics --> Dashboard --> Operator
Metrics --> Alarms --> Operator
Operator --> Logs --> Correlation --> Diagnosis --> Runbook
```
