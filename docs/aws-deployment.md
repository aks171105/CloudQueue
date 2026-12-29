# Approval-only deployment plan

No live deployment is authorized. Complete the [cost gate](cost-management.md) and obtain explicit approval for identity setup, infrastructure, smoke requests and separately any load, fault injection or deletion. Use one dedicated sandbox account and region. Before making changes confirm the account with aws sts get-caller-identity.

## Identity and protection

1. Protect main with reviews and required CI. In GitHub Settings → Environments create aws-dev, allow only main, require a reviewer and prevent self-review where supported. Restrict editing workflow files. Keep automation disabled if protection is unavailable.
2. In IAM add the GitHub OIDC provider https://token.actions.githubusercontent.com with audience sts.amazonaws.com. For the deployment role use the following trust statement inside a Version 2012-10-17 policy. Replace ACCOUNT with the verified account number. Check the actual subject format for the repository before granting access, including any immutable owner and repository IDs.
```json
{"Effect":"Allow","Principal":{"Federated":"arn:aws:iam::ACCOUNT:oidc-provider/token.actions.githubusercontent.com"},"Action":"sts:AssumeRoleWithWebIdentity","Condition":{"StringEquals":{"token.actions.githubusercontent.com:aud":"sts.amazonaws.com","token.actions.githubusercontent.com:sub":"repo:aks171105@190359592/CloudQueue@1516983809:environment:aws-dev"}}}
```
3. Grant the deployment role CloudFormation change-set creation, description, execution and stack inspection for cloudqueue-dev, the SAM transform and associated changesets. Limit S3 list, get and put to the dedicated private artifact bucket and stack prefix. Permit iam:PassRole only for the execution role to cloudformation.amazonaws.com. Scope execute-api:Invoke to the dev routes. For initial bootstrap approve the exact generated API ID after creation before granting smoke access or use a reviewed dedicated-account bootstrap policy. Never grant administrator access.
4. The separate execution role trusts CloudFormation. Limit resource lifecycle actions to the stack's Lambda functions, mapping, generated IAM roles and policies, queues, table, REST resources, log groups, dashboard and alarms. Review generated names and permissions boundaries. Restrict passing function roles to Lambda. Prevent changes to deployment identities. Policies require account-specific review and are untested.
5. Set environment variables REGION, STACK (cloudqueue-dev), ARTIFACT_BUCKET, EXECUTION_ROLE and DEPLOY_ROLE in GitHub environment variables. Use role ARNs. Set repository variable AWS_ENABLED=true only after approval. Keep AUTO_DEPLOY unset for manual dispatch. No access keys go in GitHub.

## Release and validation

Actions → Deploy → Run workflow on main. The same revision must pass CI. Review the environment approval, then the job uses temporary credentials, SAM deploy, stack status and scripts/smoke.py. The signed smoke uses a unique synthetic order and at most ten reads. The summary records stack, SHA and status. After separate authorization setting AUTO_DEPLOY=true triggers this sequence on main pushes. Remove both enable variables to disarm it.

Use the Endpoint output with SigV4 execute-api in the chosen region. Verify resource names, mapping state, matching Accepted and Processed logs, strong GET, duplicate suppression, queue metrics, dashboard widgets and alarm state. Record sanitized run links, revision and timestamps. Separately authorize any replay or controlled alarm exercise. A failed smoke after a successful stack update requires investigation and possibly a reviewed revert.

## Cleanup after explicit deletion approval

Stop traffic, disable deploys, verify account, region and stack outputs, and preserve needed rows and failed messages. Inspect before deleting.
```powershell
aws cloudformation list-stack-resources --stack-name cloudqueue-dev
# Destructive. Run only after explicit approval for this exact stack.
aws cloudformation delete-stack --stack-name cloudqueue-dev
aws cloudformation wait stack-delete-complete --stack-name cloudqueue-dev
```
Deletion loses the demo table, queues and logs. Check retained artifacts, object versions, roles, alarms and billing. Remove only separately approved dedicated artifacts. Never delete a shared bucket or shared identity provider.
