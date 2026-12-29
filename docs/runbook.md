# CloudQueue on-call guide

This is a rehearsal guide. No live incident is claimed. Use only with approved access. P1 indicates widespread outage, integrity or budget risk. P2 indicates degraded service. P3 is isolated and recoverable. Escalate P1 immediately to the project owner. Escalate P2 if unresolved after two evaluation periods or if retention is threatened. Record UTC interval, revision, resource, correlation or message IDs and actions. Keep payloads private.

## Read-only context for all incidents

Confirm account and region first. Set the approved stack name. Run in PowerShell.

```powershell
$stack='cloudqueue-dev'
aws sts get-caller-identity
aws configure get region
function Get-StackResourceId($logical) {
 aws cloudformation describe-stack-resource --stack-name $stack --logical-resource-id $logical --query StackResourceDetail.PhysicalResourceId --output text
}
$worker=Get-StackResourceId Worker
$producer=Get-StackResourceId Producer
$reader=Get-StackResourceId Retrieval
$q=Get-StackResourceId Queue
$dead=Get-StackResourceId Dead
$table=Get-StackResourceId Orders
aws cloudwatch describe-alarms --state-value ALARM --query "MetricAlarms[?starts_with(AlarmName, '$stack')]"
```

Use [monitoring](monitoring.md) for dimensions and log queries. After mitigation observe at least two clean periods with traffic. For rollback redeploy a reviewed known-good revision through a revert on main and the protected workflow after approval. Preserve data and check schema compatibility first.

## 1. Gateway 5xx • P1 if widespread

Compare 5XXError and integration time with producer and reader errors. Inspect stage wiring and timed-out requests.
```powershell
aws apigateway get-stage --rest-api-id (Get-StackResourceId Api) --stage-name dev
aws logs tail "/aws/lambda/$reader" --since 10m
```
If only one IAM identity gets 500 and the handler has no matching log, check the integration credentials mode. For caller passthrough verify the caller can invoke that specific Lambda as well as the REST route. This occurred in the hosted verification exercise. A 503 can be a caught dependency error. Check incidents 2 and 6. Restore broken integration permissions or revert the last route change. Verify a signed submission and retrieval within the approved request allowance. Escalate persistent gateway-only failures to the platform owner.

## 2. Producer • P1 if sends stop

Check Accepted versus PublishFailed, timeout reports, Errors and Duration.
```powershell
aws lambda get-function-configuration --function-name $producer --query '[Timeout,Role,Environment.Variables.QUEUE_URL]'
aws logs tail "/aws/lambda/$producer" --since 10m
```
Compare URL with $q, check SendMessage scope and queue availability. Repair configuration through SAM or revert the policy revision. Retry ambiguous submissions with the same key. Verify a message ID and eventual row. Escalate access denials to IAM administration.

## 3. Growing queue • P2 rising age, P1 near expiry

```powershell
aws sqs get-queue-attributes --queue-url $q --attribute-names All
aws lambda list-event-source-mappings --function-name $worker
aws logs tail "/aws/lambda/$worker" --since 10m
```
Compare age, visible and in-flight counts, deletes, receive counts, worker throttles and database errors. Check disabled mapping, concurrency cap, slow batches or dependency saturation. Pause synthetic producers first. Recover dependencies before proposing higher concurrency. Reverse recent batch changes if needed. Confirm age and depth fall and new orders finish. Escalate sustained saturation to capacity owner.

## 4. Dead letters • P2, P1 for unexplained loss

Check DeadLetters and failed operation counts. First inspect attributes.
```powershell
aws sqs get-queue-attributes --queue-url $dead --attribute-names All
```
The next diagnostic **changes visibility and receive count**. Obtain operator approval. It omits bodies and receipt handles.
```powershell
aws sqs receive-message --queue-url $dead --max-number-of-messages 1 --visibility-timeout 15 --message-system-attribute-names All --query 'Messages[].{Id:MessageId,Meta:Attributes}'
```
Trace source logs by ID. Separate malformed messages and conflicts from repaired transient failures. Preserve originals. Never bulk replay a mixed queue. For a fully reviewed queue only, obtain explicit replay approval, resolve both ARNs and start slowly.
```powershell
$arn=aws sqs get-queue-attributes --queue-url $dead --attribute-names QueueArn --query Attributes.QueueArn --output text
$dest=aws sqs get-queue-attributes --queue-url $q --attribute-names QueueArn --query Attributes.QueueArn --output text
aws sqs start-message-move-task --source-arn $arn --destination-arn $dest --max-number-of-messages-per-second 1
aws sqs list-message-move-tasks --source-arn $arn
```
If failures recur stop the active move with approved `aws sqs cancel-message-move-task --task-handle $handle` using the returned handle. Already moved records remain. Check order IDs because replay can change message IDs. Confirm persisted totals and no renewed DLQ growth. Escalate undecodable records to the producer owner. No purge.

## 5. Conflicting IDs • P2, P1 if data changed

Use Conflict logs and correlate both submissions. Query a trusted synthetic key.
```powershell
aws dynamodb get-item --table-name $table --consistent-read --key '{"order_id":{"S":"order-12345"}}' --projection-expression 'payload_hash,correlation_id'
```
Check canonical hashes with common.validate and digest in an authorized environment. Reused keys or changed quantities commonly explain this. Preserve the row, revert faulty client key generation and quarantine conflicts. Verify original hash and falling Conflict counts. Refer corrections to the data owner.

## 6. Database throttles • P2

```powershell
aws dynamodb describe-table --table-name $table --query 'Table.[TableStatus,BillingModeSummary,OnDemandThroughput]'
aws logs tail "/aws/lambda/$worker" --since 5m
```
Compare ThrottledRequests, GetItem and PutItem latency, DatabaseError and retry counts. Look for hot IDs or rate limits. Reduce input, allow visibility retries and reverse an aggressive scaling change. Check queue drain before replay. Escalate quota or capacity changes for cost review.

## 7. Elevated latency • P2

```powershell
aws logs tail "/aws/lambda/$producer" --since 15m --filter-pattern REPORT
aws logs tail "/aws/lambda/$worker" --since 15m --filter-pattern REPORT
```
Compare gateway p99, integration time, Lambda Init Duration, DynamoDB latency and age. Fast 202s can coexist with slow completion. Compare submission time with the first successful GET. Stop artificial load, roll back slow code and verify both paths with the same traffic mix. Escalate unexplained regional delays.

## 8. Deployment failure • P3 if rollback healthy, otherwise P1

```powershell
gh run list --workflow deploy.yml
gh run view $runId --log-failed
aws cloudformation describe-stack-events --stack-name $stack --max-items 15
```
Find the first failed step and stack resource. Reproduce SAM build, inspect OIDC subject and PassRole. Let automatic rollback settle. Never delete a failed stack to clear status. Revert incompatible changes, re-run checks and verify stack status plus smoke. Escalate UPDATE_ROLLBACK_FAILED to the stack administrator.

## 9. Unexpected usage • P1 under the zero budget

```powershell
aws cloudformation list-stack-resources --stack-name $stack
aws logs describe-log-groups --log-group-name-prefix "/aws/lambda/$stack" --query 'logGroups[].[logGroupName,storedBytes]'
```
Compare request counts, invocations, DLQ loops and log volume with Billing and Credits. Stop generators and disable further deployments. Investigate unexpected principals. Revert rate changes. Seek approval for targeted cleanup per the deployment guide. Confirm resources disappear, traffic stops and delayed billing updates settle. Escalate possible credential misuse immediately.
