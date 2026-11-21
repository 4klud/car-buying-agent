import {
  AgentCoreApplication,
  type AgentCoreApplicationProps,
} from '@aws/agentcore-cdk';

import {
  Arn,
  Stack,
  aws_iam as iam,
  type StackProps,
} from 'aws-cdk-lib';

import { Construct } from 'constructs';

export interface AgentCoreStackProps extends StackProps {
  application: AgentCoreApplicationProps;
}

export class AgentCoreStack extends Stack {
  public readonly application: AgentCoreApplication;

  constructor(scope: Construct, id: string, props: AgentCoreStackProps) {
    super(scope, id, props);

    const account = Stack.of(this).account;
    const partition = Stack.of(this).partition;

    // Dedicated IAM execution role for the Car-Buying AgentCore Runtime.
    const executionRole = new iam.Role(
      this,
      'CarBuyingRuntimeExecutionRole',
      {
        assumedBy: new iam.ServicePrincipal(
          'bedrock-agentcore.amazonaws.com',
          {
            conditions: {
              StringEquals: {
                'aws:SourceAccount': account,
              },
              ArnLike: {
                'aws:SourceArn': Arn.format(
                  {
                    service: 'bedrock-agentcore',
                    resource: 'runtime',
                    resourceName: 'carbuyingagent_default_carbuyingruntime*',
                  },
                  this,
                ),
              },
            },
          },
        ),
        description:
          'Least-privilege execution role for Car-Buying AgentCore Runtime',
      },
    );

    // Restrict Bedrock access to Claude Sonnet 4.6.
    executionRole.addToPolicy(
      new iam.PolicyStatement({
        actions: [
          'bedrock:InvokeModel',
          'bedrock:InvokeModelWithResponseStream',
          'bedrock:CountTokens',
        ],
        resources: [
          `arn:${partition}:bedrock:us-west-2:${account}:inference-profile/us.anthropic.claude-sonnet-4-6`,
          `arn:${partition}:bedrock:us-east-1::foundation-model/anthropic.claude-sonnet-4-6`,
          `arn:${partition}:bedrock:us-east-2::foundation-model/anthropic.claude-sonnet-4-6`,
          `arn:${partition}:bedrock:us-west-2::foundation-model/anthropic.claude-sonnet-4-6`,
        ],
      }),
    );

    // Preserve the existing AgentCore application configuration for now.
    // CloudWatch Logs: runtime log groups and streams.
    executionRole.addToPolicy(
      new iam.PolicyStatement({
        actions: [
          'logs:CreateLogGroup',
          'logs:DescribeLogStreams',
        ],
        resources: [
          `arn:${partition}:logs:${this.region}:${account}:log-group:/aws/bedrock-agentcore/runtimes/*`,
        ],
      }),
    );

    executionRole.addToPolicy(
      new iam.PolicyStatement({
        actions: ['logs:DescribeLogGroups'],
        resources: [
          `arn:${partition}:logs:${this.region}:${account}:log-group:*`,
        ],
      }),
    );

    executionRole.addToPolicy(
      new iam.PolicyStatement({
        actions: [
          'logs:CreateLogStream',
          'logs:PutLogEvents',
        ],
        resources: [
          `arn:${partition}:logs:${this.region}:${account}:log-group:/aws/bedrock-agentcore/runtimes/*:log-stream:*`,
        ],
      }),
    );

    // CloudWatch Logs: runtime diagnostic access.
    executionRole.addToPolicy(
      new iam.PolicyStatement({
        actions: [
          'logs:GetLogEvents',
          'logs:FilterLogEvents',
          'logs:PutResourcePolicy',
        ],
        resources: [
          `arn:${partition}:logs:${this.region}:${account}:log-group:/aws/bedrock-agentcore/runtimes/*`,
        ],
      }),
    );

    // AWS X-Ray tracing.
    executionRole.addToPolicy(
      new iam.PolicyStatement({
        actions: [
          'xray:GetSamplingRules',
          'xray:GetSamplingTargets',
          'xray:PutTelemetryRecords',
          'xray:PutTraceSegments',
        ],
        resources: ['*'],
      }),
    );

    // CloudWatch custom metrics.
    // CloudWatch custom metrics.
    executionRole.addToPolicy(
      new iam.PolicyStatement({
        actions: ['cloudwatch:PutMetricData'],
        resources: ['*'],
        conditions: {
          StringEquals: {
            'cloudwatch:namespace': 'bedrock-agentcore',
          },
        },
      }),
    );

    // AgentCore workload identity.
    executionRole.addToPolicy(
      new iam.PolicyStatement({
        actions: [
          'bedrock-agentcore:GetWorkloadAccessToken',
          'bedrock-agentcore:GetWorkloadAccessTokenForJWT',
          'bedrock-agentcore:GetWorkloadAccessTokenForUserId',
        ],
        resources: [
          `arn:${partition}:bedrock-agentcore:${this.region}:${account}:workload-identity-directory/default`,
          `arn:${partition}:bedrock-agentcore:${this.region}:${account}:workload-identity-directory/default/workload-identity/*`,
        ],
      }),
    );

    // Read access to CDK bootstrap assets used by CodeZip.
    const assetBucket =
      `cdk-hnb659fds-assets-${account}-${this.region}`;

    executionRole.addToPolicy(
      new iam.PolicyStatement({
        actions: [
          's3:GetBucket*',
          's3:GetObject*',
          's3:List*',
        ],
        resources: [
          `arn:${partition}:s3:::${assetBucket}`,
          `arn:${partition}:s3:::${assetBucket}/*`,
        ],
      }),
    );
    // Connect the custom execution role to the Car-Buying Runtime.
    const applicationProps: AgentCoreApplicationProps = {
      ...props.application,
      spec: {
        ...props.application.spec,
        runtimes: props.application.spec.runtimes.map((runtime) =>
          runtime.name === 'carbuyingruntime'
            ? {
                ...runtime,
                executionRoleArn: executionRole.roleArn,
              }
            : runtime,
        ),
      },
    };

    this.application = new AgentCoreApplication(
      this,
      'Application',
      applicationProps,
    );
  }
}