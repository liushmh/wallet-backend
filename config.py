# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0

import logging

from aws_cdk import (
    aws_logs
)

# For log_retention, see https://docs.aws.amazon.com/cdk/api/latest/python/aws_cdk.aws_logs/RetentionDays.html for possible values

env_dev = {
    'region': 'us-east-1', 
    'face_token_stack': 'FACE', 
    'usdt_token_stack': 'USDT'
}

env_qat = {
    'region': 'us-east-1', 
    'face_token_stack': 'FACE', 
    'usdt_token_stack': 'USDT'
}

env_prod = {
    'region': 'us-east-1', 
    'face_token_stack': 'app-wallet-face-prod',
    'usdt_token_stack': 'app-wallet-usdt-prod'
}

config = {
    'log_retention': aws_logs.RetentionDays.ONE_MONTH, # See note above
    'ledger_name': 'wallet', # See for valid names: https://docs.aws.amazon.com/qldb/latest/developerguide/limits.html#limits.naming
    'log_level': str(logging.INFO),
    'qldb_table_name': 'Wallet',
    'qldb_red_packet_table_name': 'RedPacket',
    'shard_count': 1, # Kinesis Stream shard count
    'ttl_attribute': 'expire_timestamp', # Specify 'expire_timestamp' to enable TTL or None to disable TTL
    'expire_after_days': 30 # This property needs to be set to enable TTL on the transactions table in DynamoDB
}

config_usdt = {
    'log_retention': aws_logs.RetentionDays.ONE_MONTH, # See note above
    'ledger_name': 'usdt-wallet', # See for valid names: https://docs.aws.amazon.com/qldb/latest/developerguide/limits.html#limits.naming
    'log_level': str(logging.INFO),
    'qldb_table_name': 'Wallet',
    'qldb_red_packet_table_name': 'RedPacket',
    'shard_count': 1, # Kinesis Stream shard count
    'ttl_attribute': 'expire_timestamp', # Specify 'expire_timestamp' to enable TTL or None to disable TTL
    'expire_after_days': 30 # This property needs to be set to enable TTL on the transactions table in DynamoDB
}
