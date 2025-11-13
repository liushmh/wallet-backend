#!/usr/bin/env python3

import aws_cdk as cdk
import os
from token_stack import TokenStack
from config import env_dev, env_qat, env_prod

# Retrieve the environment variable
env_param_value = os.environ.get('DEPL_ENV', 'dev').lower()

# Select environment configuration
env_config = env_dev
if env_param_value == "qat":
  env_config = env_qat
elif env_param_value == "prod":
  env_config = env_prod


# Get stack names from config
FACE_STACK = env_config['face_token_stack']
USDT_STACK = env_config['usdt_token_stack']

# Create CDK app
app = cdk.App()

# Create stacks with environment configuration
TokenStack(
  app,
  FACE_STACK,
  env=cdk.Environment(
    account=env_config['account'],
    region=env_config['region']
  )
)

TokenStack(
  app,
  USDT_STACK,
  env=cdk.Environment(
    account=env_config['account'],
    region=env_config['region']
  )
)

app.synth()
