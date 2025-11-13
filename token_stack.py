import os
from aws_cdk import (
    aws_lambda,
    aws_iam,
    aws_apigateway,
    CfnOutput,
    Stack,
    Duration
)
from aws_cdk.aws_lambda_python_alpha import PythonFunction, PythonLayerVersion
from constructs import Construct
from config import config, config_usdt, env_prod, env_qat, env_dev
from cdk.cdk_stack import CdkStack


class TokenStack(Stack):
    
    def __init__(self, scope: Construct, id: str, **kwargs) -> None:
        super().__init__(scope, id, **kwargs)
        
        # Get environment from context or environment variable
        env_param_value = self.node.try_get_context('env') or os.environ.get('DEPL_ENV', 'dev').lower()
        
        # Determine if this is a FACE or USDT stack
        is_face_token = 'face' in id.lower()
        config_to_use = config if is_face_token else config_usdt
        token_type = 'FACE' if is_face_token else 'USDT'
        
        # Create the DynamoDB stack (it will get env from context)
        ddb_stack = CdkStack(self, f"DynamoDBStack-{token_type}")
        
        # Common environment variables for Lambda functions
        common_env_vars = {
            **ddb_stack.lambda_environment,
            "LEDGER_NAME": config_to_use['ledger_name'],  # Keeping for backward compatibility
            "QLDB_TABLE_NAME": config_to_use['qldb_table_name'],
            "QLDB_RED_PACKET_TABLE_NAME": config_to_use['qldb_red_packet_table_name'],
            "ENV": env_param_value.upper()
        }
        
        # Create Lambda functions with the appropriate environment variables
        self.create_lambda_functions(common_env_vars, token_type, ddb_stack.lambda_policy)
    
    def create_lambda_functions(self, env_vars, token_type, ddb_policy):
        """Create Lambda functions with the given environment variables and permissions"""

        SYM = ''
        if token_type != 'FACE':
            SYM = token_type.lower()+'-'

        # Create a role for Lambda functions
        lambda_role = aws_iam.Role(
            self, f"LambdaRole-{token_type}",
            assumed_by=aws_iam.ServicePrincipal("lambda.amazonaws.com"),
            managed_policies=[
                aws_iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AWSLambdaBasicExecutionRole"
                )
            ]
        )
        
        # Add DynamoDB permissions
        lambda_role.add_to_policy(ddb_policy)
        
        # Create shared dependencies layer
        dependencies_layer = PythonLayerVersion(
            self, f"DependenciesLayer-{token_type}",
            entry="lambda/layers/dependencies",
            compatible_runtimes=[aws_lambda.Runtime.PYTHON_3_13],
            description=f"Shared dependencies (boto3, numpy) for {token_type} Lambda functions"
        )
        
        # Create Lambda function for creating red packets
        create_red_packet_lambda = PythonFunction(
            self, f"CreateRedPacketLambda-{token_type}",
            function_name=f"{SYM}create-red-packet-lambda",
            runtime=aws_lambda.Runtime.PYTHON_3_13,
            handler="create_red_packet_lambda_handler",
            entry="lambda/lambda_red_packet",
            index="lambda_function.py",
            role=lambda_role,
            environment=env_vars,
            timeout=Duration.seconds(60),
            memory_size=512,
            layers=[dependencies_layer]
        )
        
        # Create Lambda function for opening red packets
        open_red_packet_lambda = PythonFunction(
            self, f"OpenRedPacketLambda-{token_type}",
            function_name=f"{SYM}open-red-packet-lambda",
            runtime=aws_lambda.Runtime.PYTHON_3_13,
            handler="open_red_packet_lambda_handler",
            entry="lambda/lambda_red_packet",
            index="lambda_function.py",
            role=lambda_role,
            environment=env_vars,
            timeout=Duration.seconds(60),
            memory_size=512,
            layers=[dependencies_layer]
        )
        
        # Create Lambda function for getting red packet info
        get_red_packet_lambda = PythonFunction(
            self, f"GetRedPacketLambda-{token_type}",
            function_name=f"{SYM}get-red-packet-lambda",
            runtime=aws_lambda.Runtime.PYTHON_3_13,
            handler="get_red_packet_lambda_handler",
            entry="lambda/lambda_get_red_packet",
            index="lambda_function.py",
            role=lambda_role,
            environment=env_vars,
            timeout=Duration.seconds(10),
            memory_size=128,
            layers=[dependencies_layer]
        )
        
        # Create API Gateway
        api = aws_apigateway.RestApi(
            self, f"RedPacketApi-{token_type}",
            rest_api_name=f"RedPacket API - {token_type}",
            description=f"API for {token_type} red packet operations"
        )
        
        # Add resources and methods to the API
        red_packet_resource = api.root.add_resource("red-packet")
        
        # POST /red-packet - Create red packet
        create_integration = aws_apigateway.LambdaIntegration(
            create_red_packet_lambda,
            request_templates={"application/json": '{"httpMethod": "POST", "body": $input.json("$")}'}
        )
        red_packet_resource.add_method(
            "POST", create_integration,
            api_key_required=False
        )
        
        # POST /red-packet/open - Open red packet
        open_resource = red_packet_resource.add_resource("open")
        open_integration = aws_apigateway.LambdaIntegration(
            open_red_packet_lambda,
            request_templates={"application/json": '{"httpMethod": "POST", "body": $input.json("$")}'}
        )
        open_resource.add_method(
            "POST", open_integration,
            api_key_required=False
        )
        
        # GET /red-packet/{id}
        get_red_packet_resource = red_packet_resource.add_resource("{id}")
        get_integration = aws_apigateway.LambdaIntegration(
            get_red_packet_lambda,
            request_templates={"application/json": '{"httpMethod": "GET", "pathParameters": $input.params().path}'}
        )
        get_red_packet_resource.add_method(
            "GET", get_integration,
            api_key_required=False
        )
        
        # Output the API endpoint
        CfnOutput(
            self, f"ApiEndpoint{token_type}",
            value=api.url,
            description=f"API Gateway endpoint URL for {token_type} red packet service"
        )
