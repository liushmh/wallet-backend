# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0

import boto3
from boto3.dynamodb.conditions import Key
import os
import logging
import json
import decimal
from aws_xray_sdk.core import xray_recorder
from aws_xray_sdk.core import patch_all

from datetime import datetime, timedelta


# Helper class to convert a DynamoDB item to JSON.
class DecimalEncoder(json.JSONEncoder):
    def default(self, o):
        if isinstance(o, decimal.Decimal):
            if o % 1 > 0:
                return float(o)
            else:
                return int(o)
        return super(DecimalEncoder, self).default(o)


logger = logging.getLogger()
logger.setLevel(int(os.getenv('LOG_LEVEL')))
TABLE_NAME = os.getenv('DDB_TABLE_NAME')

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(TABLE_NAME)
return_object = {}


def return_error(message, http_status_code=500):
    global return_object
    return_message = {'status': 'Error', 'message': message}
    return_object = {
        "statusCode": http_status_code,
        "body": return_message,
        "isBase64Encoded": False
    }
    logger.error(return_message)

    return return_object['body']


def query_transactions(account_id, durationType, timeRange={}, page={}):
    return_message = {}
    global return_object

    limit = page.get('limit')
    nextToken = json.loads(page.get('nextToken')) if page.get('nextToken') else None


    if timeRange.get('startTime') and timeRange.get('endTime'):
        startTime = timeRange.get('startTime')
        endTime = timeRange.get('endTime')
        if nextToken:
            response = table.query(TableName=TABLE_NAME,
                                   Select='ALL_ATTRIBUTES',
                                   Limit=limit,
                                   ExclusiveStartKey=nextToken,
                                   KeyConditionExpression=Key('accountId').eq(account_id) & Key('txTime').between(startTime, endTime))
        else:
            response = table.query(TableName=TABLE_NAME,
                                   Select='ALL_ATTRIBUTES',
                                   Limit=limit,
                                   KeyConditionExpression=Key('accountId').eq(account_id) & Key('txTime').between(startTime, endTime))
    else:
        interval = 7 if durationType <= 1 else 30  # 1 = last week, 2 = last month
        startTime = datetime.now() - timedelta(days=interval)
        fmtTime = startTime.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
        logger.info(f"Querying DynamoDB for account with id {account_id}")
        if nextToken:
            response = table.query(TableName=TABLE_NAME,
                                   Select='ALL_ATTRIBUTES',
                                   Limit=limit,
                                   ExclusiveStartKey=nextToken,
                                   KeyConditionExpression=Key('accountId').eq(account_id) & Key('txTime').gte(fmtTime))
        else:
            response = table.query(TableName=TABLE_NAME,
                                   Select='ALL_ATTRIBUTES',
                                   Limit=limit,
                                   KeyConditionExpression=Key('accountId').eq(account_id) & Key('txTime').gte(fmtTime))

    return_message['transactions'] = response['Items']
    return_message['nextToken'] = json.dumps(response.get('LastEvaluatedKey')) if response.get('LastEvaluatedKey') else None

    http_status_code = 200
    return_message['status'] = 'Ok'
    logger.info(f"return_message: {return_message}")
    return_object = {
        "statusCode": http_status_code,
        "body": return_message,
        "isBase64Encoded": False
    }


def lambda_handler(event, context):
    logger.info(f"Event received: {json.dumps(event)}")

    global return_object
    return_object = {}

    evt = event
    body = {**(json.loads(evt.get('body', '{}'))), **evt.get('arguments', {}), **evt.get('identity', {}).get('resolverContext', {})}
    if not 'accountId' in body and 'userId' in body:
        body['accountId'] = body['userId']
    logger.info(f"Parsed event body: {json.dumps(body)}")

    durationType = body.get('durationType', 1)
    startTime = body.get('startTime')
    endTime = body.get('endTime')
    limit = body.get('limit', 300)
    nextToken = body.get('nextToken')

    if body['accountId']:
        try:
            query_transactions(body['accountId'], durationType,
                               {'startTime': startTime, 'endTime': endTime},
                               {'limit': limit, 'nextToken': nextToken}, )
        except Exception as e:
            return_error(str(e), http_status_code=500)
    else:
        return_error('accountId not specified', http_status_code=400)

    return return_object['body']
