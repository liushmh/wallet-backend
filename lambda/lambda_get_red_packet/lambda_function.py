# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0

import os
import logging
import json
from decimal import Decimal
from ddb_helper import RedPacketManager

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


def get_red_packet(red_packet_id):
  """
  Get red packet details from DynamoDB instead of QLDB
  """
  return_message = {}
  global return_object

  # Get red packet from DynamoDB
  packet_result = RedPacketManager.get_red_packet(red_packet_id)

  if packet_result['status'] != 'Ok':
    return_error(f"Red packet {red_packet_id} not found", http_status_code=400)
    return return_object

  from_doc = packet_result['redPacket']

  # Convert Decimal to int/float for JSON serialization
  def convert_decimal(obj):
    if isinstance(obj, Decimal):
      return int(obj) if obj % 1 == 0 else float(obj)
    return obj

  return_message['amount'] = convert_decimal(from_doc.get('amount'))
  return_message['num'] = convert_decimal(from_doc.get('num'))
  return_message['initAmount'] = convert_decimal(from_doc.get('initAmount'))
  return_message['initNum'] = convert_decimal(from_doc.get('initNum'))
  return_message['groupId'] = from_doc.get('groupId')
  return_message['status'] = from_doc.get('status')
  return_message['cover'] = from_doc.get('cover', '')
  return_message['comments'] = from_doc.get('comments', '')
  return_message['creator'] = from_doc.get('creator')
  return_message['timestamp'] = from_doc.get('timestamp')

  # Convert openUsers list
  return_message['openUsers'] = []
  for user in from_doc.get('openUsers', []):
    return_message['openUsers'].append({
      'userId': user.get('accountId'),
      'amount': convert_decimal(user.get('amount')),
      'timestamp': user.get('timestamp')
    })

  http_status_code = 200
  return_message['status'] = 'Ok'
  return_object = {
    "statusCode": http_status_code,
    "body": return_message,
    "isBase64Encoded": False
  }
  logger.info(f"Retrieved red packet {red_packet_id}")
  return return_object['body']


def get_red_packet_lambda_handler(event, context):
  """Lambda handler for getting red packet details - now using DynamoDB"""
  logger.info(f"Event received: {json.dumps(event)}")

  global return_object
  return_object = {}

  try:
    evt = event
    body = {**(json.loads(evt.get('body', '{}'))), **evt.get('arguments', {}), **evt.get('identity', {}).get('resolverContext', {})}

    # Validate required field
    if not body.get('redPacketId'):
      return_error('redPacketId is required', http_status_code=400)
      return return_object['body']

    # Get red packet
    get_red_packet(body['redPacketId'])

  except Exception as e:
    logger.error(f"Error in get_red_packet_lambda_handler: {e}")
    return_error(str(e), http_status_code=500)
    return return_object

  return return_object.get('body', return_object)
