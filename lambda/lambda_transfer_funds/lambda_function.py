# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0

from pyqldb.driver.qldb_driver import QldbDriver
from pyqldb.config.retry_config import RetryConfig
import os
import logging
import json
from aws_xray_sdk.core import xray_recorder
from aws_xray_sdk.core import patch_all

logger = logging.getLogger()
logger.setLevel(int(os.getenv('LOG_LEVEL')))

LEDGER_NAME = os.getenv('LEDGER_NAME')
QLDB_TABLE_NAME = os.getenv('QLDB_TABLE_NAME')
retry_config = RetryConfig(retry_limit=3)

# Initialize the driver
qldb_driver = QldbDriver(ledger_name=LEDGER_NAME, retry_config=retry_config)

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


def transfer_funds(account_from, account_to, amount, action, executor):
    return_message = {}
    global return_object

    logger.info(f"action: {action}")

    cursor = executor.execute_statement(
        f"SELECT count(accountId) as number_of_accounts FROM \"{QLDB_TABLE_NAME}\" WHERE accountId = ? ", account_from)

    from_doc = next(cursor, None)
    if from_doc:
        if from_doc['number_of_accounts'] > 1:
            return_error(f"More than one account with user id {account_from}", http_status_code=500)
            return return_object

        if from_doc['number_of_accounts'] == 0:
            return_error(f"Account {account_from} not found", http_status_code=400)
            return return_object

    cursor = executor.execute_statement(
        f"SELECT count(accountId) as number_of_accounts FROM \"{QLDB_TABLE_NAME}\" WHERE accountId = ? ", account_to)

    to_doc = next(cursor, None)
    if to_doc:
        if to_doc['number_of_accounts'] > 1:
            return_error(f"More than one account with user id {account_to}", http_status_code=500)
            return return_object

        if to_doc['number_of_accounts'] == 0:
            return_error(f"Account {account_to} not found", http_status_code=400)
            return return_object

    cursor = executor.execute_statement(f"SELECT accountId, balance FROM \"{QLDB_TABLE_NAME}\" WHERE accountId = ?", account_from)

    from_doc = next(cursor, None)
    if from_doc['balance'] - amount < 0:
        return_error(f"Funds too low. Cannot deduct {amount} from account {account_from}", http_status_code=400)
        return return_object
    else:
        return_message['accountId'] = from_doc['accountId']
        return_message['oldBalance'] = from_doc['balance']
        return_message['newBalance'] = from_doc['balance'] - amount
        executor.execute_statement(
            f"UPDATE \"{QLDB_TABLE_NAME}\" SET balance = ?, counterParty = ?, balanceChange = ?, latestAction = ? WHERE accountId = ?",
            return_message['newBalance'], account_to, -amount, action, account_from)

        cursor = executor.execute_statement(f"SELECT accountId, balance FROM \"{QLDB_TABLE_NAME}\" WHERE accountId = ?", account_to)
        to_doc = next(cursor, None)

        return_message['accountTo'] = to_doc['accountId']
        executor.execute_statement(
            f"UPDATE \"{QLDB_TABLE_NAME}\" SET balance = ?, counterParty = ?, balanceChange = ?, latestAction = ? WHERE accountId = ?",
            to_doc['balance'] + amount, account_from, amount, action, account_to)

    http_status_code = 200
    return_message['status'] = 'Ok'
    return_object = {
        "statusCode": http_status_code,
        "body": return_message,
        "isBase64Encoded": False
    }

    return return_object


def lambda_handler(event, context):
    logger.info(f"Event received: {json.dumps(event)}")

    global return_object
    return_object = {}

    evt = event
    body = {**(json.loads(evt.get('body', '{}'))), **evt.get('arguments', {}), **evt.get('identity', {}).get('resolverContext', {})}
    logger.info(f"Body info: {body}")

    action = body.get('action', 'transfer')
    if body['from'] and body['to'] and body['amount'] and body['amount'] > 0:
        try:
            qldb_driver.execute_lambda(lambda executor: transfer_funds(body['from'], body['to'], body['amount'], action, executor))
        except Exception as e:
            return_error(str(e), http_status_code=500)
            return return_object
    else:
        return_error('accountId and amount not specified, or amount not greater than zero', http_status_code=400)

    return return_object['body']
