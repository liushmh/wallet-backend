# -*- coding: utf-8 -*-
"""
DynamoDB helper module for f-pw project
Handles user balance and red packet operations
Replaces QLDB functionality
"""

import os
import boto3
from decimal import Decimal
from botocore.exceptions import ClientError
import logging

logger = logging.getLogger()

# Initialize DynamoDB resource
dynamodb = boto3.resource('dynamodb', region_name=os.environ.get('AWS_REGION', 'us-east-1'))
ddb_client = boto3.client('dynamodb', region_name=os.environ.get('AWS_REGION', 'us-east-1'))

# Table names
USERS_TABLE = os.environ.get('USERS_TABLE', 'Users')
RED_PACKET_TABLE = os.environ.get('RED_PACKET_TABLE', 'RedPackets')

class UserBalanceManager:
  """
  Manages user balance operations in DynamoDB
  Compatible with f-bm Users table structure
  """

  @staticmethod
  def get_user(user_id):
    """Get user record from DynamoDB"""
    try:
      table = dynamodb.Table(USERS_TABLE)
      response = table.get_item(Key={'id': user_id})
      return response.get('Item')
    except ClientError as e:
      logger.error(f"Error getting user {user_id}: {e}")
      return None

  @staticmethod
  def get_balance(user_id, token='FACE'):
    """Get user balance for a specific token"""
    try:
      user = UserBalanceManager.get_user(user_id)
      if not user:
        logger.warning(f"User not found: {user_id}")
        return 0

      # Check if using DDB for balance
      if user.get('ddbBalance'):
        balance_field = 'balanceFace' if token == 'FACE' else 'balanceUsdt'
        balance = user.get(balance_field, 0)
        if isinstance(balance, Decimal):
          balance = float(balance)
        return balance
      else:
        logger.warning(f"User {user_id} not using DDB balance yet")
        return 0
    except Exception as e:
      logger.error(f"Error getting balance for user {user_id}: {e}")
      return 0

  @staticmethod
  def add_balance(user_id, amount, token='FACE', action='add funds'):
    """Add balance to user account"""
    try:
      table = dynamodb.Table(USERS_TABLE)
      user = UserBalanceManager.get_user(user_id)

      if not user:
        logger.error(f"User not found: {user_id}")
        return {'status': 'Error', 'message': 'User not found'}

      balance_field = 'balanceFace' if token == 'FACE' else 'balanceUsdt'
      old_balance = float(user.get(balance_field, 0)) if isinstance(user.get(balance_field, 0), Decimal) else user.get(balance_field, 0)
      new_balance = old_balance + amount

      response = table.update_item(
        Key={'id': user_id},
        UpdateExpression=f'SET {balance_field} = :new_balance, ddbBalance = :ddb_flag',
        ExpressionAttributeValues={
          ':new_balance': Decimal(str(new_balance)),
          ':ddb_flag': True
        },
        ReturnValues='ALL_NEW'
      )

      logger.info(f"Added {amount} {token} to user {user_id}. Old: {old_balance}, New: {new_balance}")

      return {
        'status': 'Ok',
        'accountId': user_id,
        'oldBalance': old_balance,
        'newBalance': new_balance
      }
    except ClientError as e:
      logger.error(f"Error adding balance to user {user_id}: {e}")
      return {'status': 'Error', 'message': str(e)}

  @staticmethod
  def deduct_balance(user_id, amount, token='FACE', action='deduct funds'):
    """Deduct balance from user account"""
    try:
      table = dynamodb.Table(USERS_TABLE)
      user = UserBalanceManager.get_user(user_id)

      if not user:
        logger.error(f"User not found: {user_id}")
        return {'status': 'Error', 'message': 'User not found'}

      balance_field = 'balanceFace' if token == 'FACE' else 'balanceUsdt'
      old_balance = float(user.get(balance_field, 0)) if isinstance(user.get(balance_field, 0), Decimal) else user.get(balance_field, 0)

      if old_balance < amount:
        logger.warning(f"Insufficient balance for user {user_id}. Balance: {old_balance}, Required: {amount}")
        return {'status': 'Error', 'message': f'Funds too low. Cannot deduct {amount} from account {user_id}'}

      new_balance = old_balance - amount

      response = table.update_item(
        Key={'id': user_id},
        UpdateExpression=f'SET {balance_field} = :new_balance, ddbBalance = :ddb_flag',
        ConditionExpression=f'{balance_field} >= :amount',
        ExpressionAttributeValues={
          ':new_balance': Decimal(str(new_balance)),
          ':amount': Decimal(str(amount)),
          ':ddb_flag': True
        },
        ReturnValues='ALL_NEW'
      )

      logger.info(f"Deducted {amount} {token} from user {user_id}. Old: {old_balance}, New: {new_balance}")

      return {
        'status': 'Ok',
        'accountId': user_id,
        'oldBalance': old_balance,
        'newBalance': new_balance
      }
    except ClientError as e:
      if e.response['Error']['Code'] == 'ConditionalCheckFailedException':
        logger.error(f"Insufficient balance for user {user_id}")
        return {'status': 'Error', 'message': 'Insufficient balance'}
      else:
        logger.error(f"Error deducting balance from user {user_id}: {e}")
        return {'status': 'Error', 'message': str(e)}


class RedPacketManager:
  """
  Manages red packet operations in DynamoDB
  Replaces QLDB RedPacket table functionality
  """

  @staticmethod
  def create_red_packet(packet_id, creator_id, group_id, amount, count, cover, comments, timestamp):
    """Create a new red packet record in DynamoDB"""
    try:
      table = dynamodb.Table(RED_PACKET_TABLE)

      item = {
        'id': packet_id,
        'creator': creator_id,
        'groupId': group_id,
        'initAmount': Decimal(str(amount)),
        'initNum': count,
        'amount': Decimal(str(amount)),  # Remaining amount
        'num': count,  # Remaining count
        'status': 'open',
        'openUsers': [],
        'cover': cover if cover else '',
        'comments': comments if comments else '',
        'timestamp': timestamp
      }

      table.put_item(Item=item)
      logger.info(f"Created red packet {packet_id}")

      return {'status': 'Ok', 'redPacket': item}
    except ClientError as e:
      logger.error(f"Error creating red packet {packet_id}: {e}")
      return {'status': 'Error', 'message': str(e)}

  @staticmethod
  def get_red_packet(packet_id):
    """Get red packet by ID"""
    try:
      table = dynamodb.Table(RED_PACKET_TABLE)
      response = table.get_item(Key={'id': packet_id})

      if 'Item' in response:
        return {'status': 'Ok', 'redPacket': response['Item']}
      else:
        return {'status': 'Error', 'message': f'Red packet {packet_id} not found'}
    except ClientError as e:
      logger.error(f"Error getting red packet {packet_id}: {e}")
      return {'status': 'Error', 'message': str(e)}

  @staticmethod
  def update_red_packet_on_open(packet_id, user_id, open_amount, timestamp):
    """Update red packet when a user opens it"""
    try:
      table = dynamodb.Table(RED_PACKET_TABLE)

      # Get current red packet state
      response = table.get_item(Key={'id': packet_id})
      if 'Item' not in response:
        return {'status': 'Error', 'message': f'Red packet {packet_id} not found'}

      red_packet = response['Item']

      # Check if user already opened
      open_users = red_packet.get('openUsers', [])
      for user in open_users:
        if user.get('accountId') == user_id:
          return {'status': 'Error', 'message': 'Cannot Open Red Packet Twice'}

      # Check if packet has remaining amount
      current_amount = float(red_packet.get('amount', 0))
      current_num = int(red_packet.get('num', 0))

      if current_amount <= 0 or current_num <= 0:
        return {'status': 'Error', 'message': 'Red packet is already opened'}

      # Update red packet
      new_amount = current_amount - open_amount
      new_num = current_num - 1

      open_user_info = {
        'accountId': user_id,
        'amount': Decimal(str(open_amount)),
        'timestamp': timestamp
      }

      open_users.append(open_user_info)

      table.update_item(
        Key={'id': packet_id},
        UpdateExpression='SET amount = :amount, num = :num, openUsers = :openUsers',
        ExpressionAttributeValues={
          ':amount': Decimal(str(new_amount)),
          ':num': new_num,
          ':openUsers': open_users
        }
      )

      logger.info(f"Updated red packet {packet_id}: user {user_id} opened {open_amount}")

      return {
        'status': 'Ok',
        'redPacketId': packet_id,
        'amount': new_amount,
        'num': new_num,
        'openAmount': open_amount
      }
    except ClientError as e:
      logger.error(f"Error updating red packet {packet_id}: {e}")
      return {'status': 'Error', 'message': str(e)}
