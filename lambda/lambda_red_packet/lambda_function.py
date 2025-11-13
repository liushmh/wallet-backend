# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0

import os
import logging
import json
import uuid
import calendar
import time
import numpy as np
from ddb_helper import UserBalanceManager, RedPacketManager

logger = logging.getLogger()
logger.setLevel(int(os.getenv('LOG_LEVEL', '20')))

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


def create_red_packet(account_from, group_id, amount, count, cover, comments):
  """
  Create a red packet using DynamoDB instead of QLDB
  """
  logger.info(f"[CREATE_RED_PACKET] Starting create_red_packet")
  logger.info(f"[CREATE_RED_PACKET] Params - user: {account_from}, group: {group_id}, amount: {amount}, count: {count}")
  logger.info(f"[CREATE_RED_PACKET] Cover: {cover}, Comments: {comments}")
  
  return_message = {}
  global return_object

  # Check if user exists and has sufficient balance
  logger.info(f"[CREATE_RED_PACKET] Checking if user exists: {account_from}")
  user = UserBalanceManager.get_user(account_from)
  if not user:
    logger.error(f"[CREATE_RED_PACKET] User not found: {account_from}")
    return_error(f"Account {account_from} not found", http_status_code=400)
    return return_object

  # Deduct balance from user (this will check sufficient funds)
  token = os.getenv('TOKEN_TYPE', 'FACE')
  # Generate packet_id first so we can use it as counter_party
  packet_id = str(uuid.uuid4())
  deduct_result = UserBalanceManager.deduct_balance(
    user_id=account_from,
    amount=amount,
    token=token,
    action='create red packet',
    counter_party=packet_id
  )

  if deduct_result['status'] != 'Ok':
    return_error(deduct_result['message'], http_status_code=400)
    return return_object

  # Create red packet record
  timestamp = calendar.timegm(time.gmtime())

  red_packet_result = RedPacketManager.create_red_packet(
    packet_id=packet_id,
    creator_id=account_from,
    group_id=group_id,
    amount=amount,
    count=count,
    cover=cover,
    comments=comments,
    timestamp=timestamp
  )

  if red_packet_result['status'] != 'Ok':
    # Rollback - refund the deducted amount
    UserBalanceManager.add_balance(
      user_id=account_from,
      amount=amount,
      token=token,
      action='refund',
      counter_party=packet_id
    )
    return_error(f"Failed to create red packet: {red_packet_result['message']}", http_status_code=500)
    return return_object

  # Prepare response
  doc_red_packet = red_packet_result['redPacket']
  # Convert Decimal to int/float for JSON serialization
  doc_red_packet = {k: (int(v) if isinstance(v, (int, float)) or (hasattr(v, '__float__') and k in ['amount', 'initAmount']) else v)
                    for k, v in doc_red_packet.items()}

  http_status_code = 200
  return_message['status'] = 'Ok'
  return_object = {
    "statusCode": http_status_code,
    "body": doc_red_packet,
    "isBase64Encoded": False
  }

  logger.info(f"Red packet {packet_id} created by {account_from}")
  return return_object


def open_red_packet(account_id, red_packet_id):
  """
  Open a red packet using DynamoDB instead of QLDB
  """
  return_message = {}
  global return_object

  # Check if user exists
  user = UserBalanceManager.get_user(account_id)
  if not user:
    return_error(f"Account {account_id} not found", http_status_code=400)
    return return_object

  # Get red packet
  packet_result = RedPacketManager.get_red_packet(red_packet_id)
  if packet_result['status'] != 'Ok':
    return_error(packet_result['message'], http_status_code=400)
    return return_object

  red_packet_doc = packet_result['redPacket']

  # Convert Decimal to int/float for calculations
  current_amount = float(red_packet_doc.get('amount', 0))
  current_num = int(red_packet_doc.get('num', 0))

  # Check if red packet is still open
  if current_amount <= 0 or current_num <= 0:
    return_error(f"Red packet is already opened", http_status_code=400)
    return return_object

  # Check if user already opened this packet
  open_users = red_packet_doc.get('openUsers', [])
  for open_user in open_users:
    if open_user.get('accountId') == account_id:
      return_error(f"Cannot Open Red Packet Twice", http_status_code=400)
      return return_object

  # Calculate open amount
  if current_num == 1:
    # Last one gets remaining amount
    open_amount = current_amount
  else:
    # Use lognormal distribution for fairness
    mean = 1 / current_num
    ratio = np.log(np.random.lognormal(mean, mean * 0.33))
    if ratio < 0:
      open_amount = 1
    else:
      open_amount = int((current_amount - 1) * ratio)
    # Ensure at least 1 and not more than remaining
    open_amount = max(1, min(open_amount, int(current_amount - current_num + 1)))

  timestamp = calendar.timegm(time.gmtime())

  # Update red packet with this open
  update_result = RedPacketManager.update_red_packet_on_open(
    packet_id=red_packet_id,
    user_id=account_id,
    open_amount=open_amount,
    timestamp=timestamp
  )

  if update_result['status'] != 'Ok':
    return_error(update_result['message'], http_status_code=400)
    return return_object

  # Add balance to user
  token = os.getenv('TOKEN_TYPE', 'FACE')
  add_result = UserBalanceManager.add_balance(
    user_id=account_id,
    amount=open_amount,
    token=token,
    action='open red packet',
    counter_party=red_packet_id
  )

  if add_result['status'] != 'Ok':
    logger.error(f"Failed to add balance to user {account_id}: {add_result['message']}")
    # Note: Red packet already updated, this is a consistency issue
    # In production, should use DynamoDB transactions
    return_error(f"Failed to credit account: {add_result['message']}", http_status_code=500)
    return return_object

  # Prepare response
  return_message['redPacketId'] = red_packet_id
  return_message['amount'] = update_result['amount']
  return_message['num'] = update_result['num']
  return_message['openAmount'] = open_amount
  return_message['status'] = 'Ok'

  http_status_code = 200
  return_object = {
    "statusCode": http_status_code,
    "body": return_message,
    "isBase64Encoded": False
  }

  logger.info(f"User {account_id} opened red packet {red_packet_id} for {open_amount}")
  return return_object


def create_red_packet_lambda_handler(event, context):
  """Lambda handler for creating red packets - now using DynamoDB"""
  logger.info(f"[HANDLER] ========== Lambda Function Started ==========")
  logger.info(f"[HANDLER] Event received: \n{json.dumps(event, indent=2)}")
  logger.info(f"[HANDLER] Environment Variables:")
  logger.info(f"[HANDLER]   USERS_TABLE: {os.environ.get('USERS_TABLE')}")
  logger.info(f"[HANDLER]   RED_PACKET_TABLE: {os.environ.get('RED_PACKET_TABLE')}")
  logger.info(f"[HANDLER]   TOKEN_TYPE: {os.environ.get('TOKEN_TYPE')}")
  logger.info(f"[HANDLER]   AWS_REGION: {os.environ.get('AWS_REGION')}")
  logger.info(f"[HANDLER]   LOG_LEVEL: {os.environ.get('LOG_LEVEL')}")

  global return_object
  return_object = {}

  try:
    evt = event
    body = {**(json.loads(evt.get('body', '{}'))), **evt.get('arguments', {}), **evt.get('identity', {}).get('resolverContext', {})}
    
    logger.info(f"[HANDLER] Parsed body: {json.dumps(body, indent=2)}")

    # Validate required fields
    if not (body.get('userId') and body.get('groupId') and body.get('count') and
            body['count'] > 0 and body.get('amount') and body['amount'] > 0):
      logger.error(f"[HANDLER] Validation failed - missing required fields")
      return_error('userId, groupId, amount, and count are required. Amount and count must be greater than zero', http_status_code=400)
      return return_object['body']

    logger.info(f"[HANDLER] Validation passed, calling create_red_packet")
    
    # Create red packet
    create_red_packet(
      account_from=body['userId'],
      group_id=body['groupId'],
      amount=body['amount'],
      count=body['count'],
      cover=body.get('cover', ''),
      comments=body.get('comments', '')
    )

  except Exception as e:
    logger.error(f"Error in create_red_packet_lambda_handler: {e}")
    return_error(str(e), http_status_code=500)
    return return_object

  return return_object.get('body', return_object)


def open_red_packet_lambda_handler(event, context):
  """Lambda handler for opening red packets - now using DynamoDB"""
  logger.info(f"Event received: {json.dumps(event)}")

  global return_object
  return_object = {}

  try:
    evt = event
    body = {**(json.loads(evt.get('body', '{}'))), **evt.get('arguments', {}), **evt.get('identity', {}).get('resolverContext', {})}

    # Validate required fields
    if not (body.get('userId') and body.get('redPacketId')):
      return_error('userId and redPacketId are required', http_status_code=400)
      return return_object['body']

    # Open red packet
    open_red_packet(
      account_id=body['userId'],
      red_packet_id=body['redPacketId']
    )

  except Exception as e:
    logger.error(f"Error in open_red_packet_lambda_handler: {e}")
    return_error(str(e), http_status_code=500)
    return return_object

  return return_object.get('body', return_object)
