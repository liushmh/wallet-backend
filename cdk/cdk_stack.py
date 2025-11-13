import os
from aws_cdk import (
  aws_dynamodb as dynamodb,
  aws_lambda as lambda_,
  aws_iam as iam,
  CfnOutput,
  RemovalPolicy,
)
from constructs import Construct
from config import config, config_usdt


class CdkStack(Construct):
  def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
    super().__init__(scope, construct_id, **kwargs)
    
    # Get Stack for region and account
    from aws_cdk import Stack
    stack = Stack.of(self)

    # Determine if this is a FACE or USDT stack
    is_face_token = 'face' in construct_id.lower()
    config_to_use = config if is_face_token else config_usdt
    token_type = 'FACE' if is_face_token else 'USDT'

    # Get environment from context or environment variable, default to 'dev'
    env_name = self.node.try_get_context('env') or os.environ.get('DEPL_ENV', 'dev').lower()

    # Create or reference the RedPackets table (specific to this service)
    red_packet_table = dynamodb.Table(
      self, f"RedPacketTable{token_type}",
      table_name=f"AppWallet-RedPackets-{token_type}-{env_name}",
      partition_key=dynamodb.Attribute(
        name="id",
        type=dynamodb.AttributeType.STRING
      ),
      billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
      removal_policy=RemovalPolicy.RETAIN if env_name in ['qat', 'prod'] else RemovalPolicy.DESTROY,
      point_in_time_recovery=env_name in ['qat', 'prod']
    )

    # Add GSI for querying by groupId if needed
    red_packet_table.add_global_secondary_index(
      index_name="byGroupId",
      partition_key=dynamodb.Attribute(
        name="groupId",
        type=dynamodb.AttributeType.STRING
      ),
      sort_key=dynamodb.Attribute(
        name="timestamp",
        type=dynamodb.AttributeType.NUMBER
      )
    )

    # Output the table names
    CfnOutput(
      stack, f"RedPacketTableName{token_type}",
      value=red_packet_table.table_name,
      description=f"Name of the {token_type} RedPacket table"
    )

    # Set table name based on environment
    users_table_name = f"Users-{env_name}"
    if env_name == 'prod':
      users_table_name = "twitter-prod-UsersTable-XLTXXPBRQN6Q"
    elif env_name == 'qat':
      users_table_name = "twitter-qat-UsersTable-1SYVH4MESSIWZ"
    
    # Transactions table name (shared across tokens, one per ledger)
    ledger_name = config_to_use['ledger_name']
    transactions_table_name = f"wallet-transactions-{ledger_name}"

    # Create IAM policy for Lambda functions
    lambda_policy = iam.PolicyStatement(
      effect=iam.Effect.ALLOW,
      actions=[
        "dynamodb:GetItem",
        "dynamodb:PutItem",
        "dynamodb:UpdateItem",
        "dynamodb:Query",
        "dynamodb:DeleteItem"
      ],
      resources=[
        red_packet_table.table_arn,
        f"arn:aws:dynamodb:{stack.region}:{stack.account}:table/{users_table_name}",
        f"arn:aws:dynamodb:{stack.region}:{stack.account}:table/{users_table_name}/index/*",
        f"arn:aws:dynamodb:{stack.region}:{stack.account}:table/{transactions_table_name}",
        f"arn:aws:dynamodb:{stack.region}:{stack.account}:table/{transactions_table_name}/index/*"
      ]
    )

    # Output environment variables for Lambda functions
    self.lambda_environment = {
      "USERS_TABLE": users_table_name,
      "RED_PACKET_TABLE": red_packet_table.table_name,
      "TRANSACTIONS_TABLE": transactions_table_name,
      "TOKEN_TYPE": token_type,
      "LOG_LEVEL": config_to_use['log_level'],
      "EXPIRE_AFTER_DAYS": "30",  # Transaction records TTL
      "TTL_ATTRIBUTE": "expire_timestamp"  # TTL attribute name
      # Note: AWS_REGION is automatically set by Lambda runtime
    }

    # Output the environment variables for reference
    CfnOutput(
      stack, f"LambdaEnvironmentVars{token_type}",
      value=str(self.lambda_environment),
      description=f"Environment variables for {token_type} Lambda functions"
    )

    # Store the policy for Lambda functions to use
    self.lambda_policy = lambda_policy
