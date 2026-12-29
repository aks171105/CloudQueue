# Approval-only deployment plan

The initial CLI deployment was approved. Further changes require fresh approval. Complete the [cost gate](cost-management.md) and obtain explicit approval for identity setup, infrastructure, smoke requests and separately any load, fault injection or deletion. Use one dedicated sandbox account and region. Before making changes confirm the account with aws sts get-caller-identity.

## Identity and protection

1. Protect main with reviews and required CI. In GitHub Settings → Environments create aws-dev, allow only main, require a reviewer and prevent self-review where supported. Restrict editing workflow files. Keep automation disabled if protection is unavailable.
2. In IAM add the GitHub OIDC provider https://token.actions.githubusercontent.com with audience sts.amazonaws.com. For the deployment role use the following trust statement inside a Version 2012-10-17 policy. Replace ACCOUNT with the verified account number. Check the actual subject format for the repository before granting access, including any immutable owner and repository IDs.
```json
{"Effect":"Allow","Principal":{"Federated":"arn:aws:iam::ACCOUNT:oidc-provider/token.actions.githubusercontent.com"},"Action":"sts:AssumeRoleWithWebIdentity","Condition":{"StringEquals":{"token.actions.githubusercontent.com:aud":"sts.amazonaws.com","token.actions.githubusercontent.com:sub":"repo:aks171105@190359592/CloudQueue@1516983809:environment:aws-dev"}}}
```
3. Grant the deployment role CloudFormation change-set creation, description, execution and stack inspection for cloudqueue-dev, the SAM transform and associated changesets. Limit S3 list, get and put to the dedicated private artifact bucket and stack prefix. Permit iam:PassRole only for the execution role to cloudformation.amazonaws.com. Scope execute-api:Invoke to the dev routes and lambda:InvokeFunction to the two HTTP handlers. For initial bootstrap approve the exact generated API ID after creation before granting smoke access or use a reviewed dedicated-account bootstrap policy. Never grant administrator access.
4. The separate execution role trusts CloudFormation. Limit resource lifecycle actions to the stack's Lambda functions, mapping, generated IAM roles and policies, queues, table, REST resources, log groups, dashboard and alarms. Review generated names and permissions boundaries. Restrict passing function roles to Lambda. Prevent changes to deployment identities. Review exact permissions for each target account. The narrower update-only policy used in the exercise is described below.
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

## Reproducing the project-specific release

For a separately authorized new installation, first create a private S3 artifact bucket with all public access blocks enabled in Mumbai. Use your own globally unique bucket name. Verify the account and Free plan. Build locally and review a CloudFormation change set before execution. These are cloud writes, so skip this section for an interview.

```powershell
$env:AWS_PROFILE='cloudqueue'
$env:AWS_DEFAULT_REGION='ap-south-1'
sam validate --lint
sam build
aws cloudformation package --template-file .aws-sam/build/template.yaml --s3-bucket $bucket --s3-prefix cloudqueue-dev --output-template-file .aws-sam/packaged.yml
aws cloudformation create-change-set --stack-name cloudqueue-dev --change-set-name initial --change-set-type CREATE --template-body file://.aws-sam/packaged.yml --capabilities CAPABILITY_IAM
aws cloudformation describe-change-set --stack-name cloudqueue-dev --change-set-name initial
# Only after review and approval
aws cloudformation execute-change-set --stack-name cloudqueue-dev --change-set-name initial
aws cloudformation wait stack-create-complete --stack-name cloudqueue-dev
```

The verified deployment path uses a pre-existing stack. Resolve the physical IDs from list-stack-resources. Adapt the trust policy to your repository, check the immutable subject with the GitHub OIDC API, and protect the environment before enabling releases. The verified configuration used the following access scopes.

| Role | Grants |
|---|---|
| GitHub release | freetier:GetAccountPlanState for the budget check. DescribeStacks, DescribeStackEvents, GetTemplate, GetTemplateSummary, CreateChangeSet, DescribeChangeSet, ExecuteChangeSet and DeleteChangeSet on the demo stack. CreateChangeSet on the regional SAM transform. PassRole only to CloudFormation for the specified execution role. Bucket location and listing on the dedicated bucket, read, write and abort multipart uploads under its cloudqueue-dev prefix. Allow execute-api:Invoke only on the two dev API routes. The integrations pass caller credentials, so grant lambda:InvokeFunction on Producer and Retrieval only. |
| Stack update | CloudFormation service trust. CreateChangeSet on the SAM transform, GetObject for packages, read existing IAM execution roles, API, event mapping, table and queue attributes. GetFunction, GetFunctionConfiguration, ListTags and UpdateFunctionCode on the three stack functions. No general resource creation or deletion. |

The OIDC release path cannot bootstrap a missing stack. Check the workflow summary and original run attempt history. The release job accepts a no-change deploy only when the stack is healthy and the signed smoke succeeds. For cleanup disable release access first. CloudFormation keeps its service role, so grant that role temporary delete permissions only for the physical resources in this stack, then delete the stack before removing the role. Confirm DELETE_COMPLETE. Inspect and remove only the dedicated artifacts and bucket. Check for other OIDC clients before removing a provider.
