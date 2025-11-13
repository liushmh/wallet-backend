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
import time
from datetime import datetime
import uuid

logger = logging.getLogger()

# Table names from environment variables
USERS_TABLE = os.environ.get('USERS_TABLE', 'Users')
RED_PACKET_TABLE = os.environ.get('RED_PACKET_TABLE', 'RedPackets')
TRANSACTIONS_TABLE = os.environ.get('TRANSACTIONS_TABLE', 'wallet-transactions')
AWS_REGION = os.environ.get('AWS_REGION', 'us-east-1')
EXPIRE_AFTER_DAYS = os.environ.get('EXPIRE_AFTER_DAYS', '30')
TTL_ATTRIBUTE = os.environ.get('TTL_ATTRIBUTE', 'expire_timestamp')

# Log configuration at module load
logger.info(f"[DDB_HELPER] Initializing DynamoDB helper")
logger.info(f"[DDB_HELPER] Environment variables:")
logger.info(f"[DDB_HELPER]   USERS_TABLE: {USERS_TABLE}")
logger.info(f"[DDB_HELPER]   RED_PACKET_TABLE: {RED_PACKET_TABLE}")
logger.info(f"[DDB_HELPER]   TRANSACTIONS_TABLE: {TRANSACTIONS_TABLE}")
logger.info(f"[DDB_HELPER]   AWS_REGION: {AWS_REGION}")
logger.info(f"[DDB_HELPER]   TOKEN_TYPE: {os.environ.get('TOKEN_TYPE', 'N/A')}")

# Initialize DynamoDB resource
dynamodb = boto3.resource('dynamodb', region_name=AWS_REGION)
ddb_client = boto3.client('dynamodb', region_name=AWS_REGION)


class BillType:
  """Bill types for transaction categorization"""
  All = 'all'
  Deposit = 'deposit'
  Withdraw = 'withdraw'
  Stick = 'stick'
  Redpacket = 'redpacket'
  Reward = 'reward'
  Refund = 'refund'
  Transfer = 'transfer'
  Pay = 'pay'
  Game = 'game'

  @classmethod
  def from_action(cls, action):
    """Convert action to bill type"""
    action_lower = action.lower()
    if 'add funds' in action_lower or 'deposit' in action_lower:
      return cls.Deposit
    elif 'withdraw' in action_lower:
      return cls.Withdraw
    elif 'red packet' in action_lower or 'redpacket' in action_lower:
      return cls.Redpacket
    elif 'transfer' in action_lower:
      return cls.Transfer
    elif 'refund' in action_lower:
      return cls.Refund
    elif any(x in action_lower for x in ['pay', 'pin', 'rocket', 'talk']):
      return cls.Pay
    elif 'game' in action_lower:
      return cls.Game
    else:
      return cls.Reward


class TransactionManager:
  """Manages transaction records in DynamoDB"""

  @staticmethod
  def days_to_seconds(days):
    """Convert days to seconds for TTL"""
    return int(days) * 24 * 60 * 60

  @staticmethod
  def record_transaction(user_id, amount, token, action, balance_after, counter_party=None, tx_id=None):
    """
    Record a transaction to the transactions table
    
    Args:
      user_id: Account ID
      amount: Transaction amount (positive for credit, negative for debit)
      token: Token type (FACE/USDT)
      action: Action description (e.g., 'create red packet', 'open red packet')
      balance_after: Balance after this transaction
      counter_party: Optional counter party ID (e.g., red packet ID, recipient ID)
      tx_id: Optional transaction ID (generates UUID if not provided)
    """
    try:
      table = dynamodb.Table(TRANSACTIONS_TABLE)
      
      # Generate transaction ID if not provided
      if not tx_id:
        tx_id = str(uuid.uuid4())
      
      # Get current timestamp
      now = datetime.utcnow()
      tx_time = now.strftime('%Y-%m-%dT%H:%M:%S.%fZ')[:-4] + 'Z'  # Format like QLDB
      unix_time = int(time.time())
      
      # Determine bill type from action
      bill_type = BillType.from_action(action)
      
      # Build transaction item
      item = {
        'accountId': user_id,
        'txTime': tx_time,
        'txId': tx_id,
        'timestamp': unix_time,
        'balance': Decimal(str(balance_after)),
        'balanceChange': Decimal(str(amount)),
        'latestAction': action,
        'billType': bill_type,
        'idAndType': f"{user_id}_{bill_type}",
        'token': token
      }
      
      # Add counter party if provided
      if counter_party:
        item['counterParty'] = counter_party
      
      # Add TTL if configured
      if TTL_ATTRIBUTE and EXPIRE_AFTER_DAYS:
        try:
          item[TTL_ATTRIBUTE] = unix_time + TransactionManager.days_to_seconds(EXPIRE_AFTER_DAYS)
        except ValueError:
          logger.warning(f"Invalid EXPIRE_AFTER_DAYS value: {EXPIRE_AFTER_DAYS}")
      
      # Write to DynamoDB
      table.put_item(Item=item)
      
      logger.info(f"[TRANSACTION] Recorded: user={user_id}, amount={amount}, action={action}, balance_after={balance_after}")
      
      return {'status': 'Ok', 'txId': tx_id}
      
    except ClientError as e:
      logger.error(f"[TRANSACTION] Error recording transaction for user {user_id}: {e}")
      logger.error(f"[TRANSACTION] Error code: {e.response['Error']['Code']}, Message: {e.response['Error']['Message']}")
      return {'status': 'Error', 'message': str(e)}
    except Exception as e:
      logger.error(f"[TRANSACTION] Unexpected error recording transaction: {e}")
      return {'status': 'Error', 'message': str(e)}

class UserBalanceManager:
  """
  Manages user balance operations in DynamoDB
  Compatible with f-bm Users table structure
  """

  @staticmethod
  def get_user(user_id):
    """Get user record from DynamoDB"""
    try:
      logger.info(f"[DDB] Getting user from table: {USERS_TABLE}, user_id: {user_id}")
      table = dynamodb.Table(USERS_TABLE)
      
      get_item_params = {'Key': {'id': user_id}}
      logger.info(f"[DDB] GetItem params: {get_item_params}")
      
      response = table.get_item(**get_item_params)
      logger.info(f"[DDB] GetItem response: {response}")
      
      item = response.get('Item')
      if item:
        logger.info(f"[DDB] User found: {user_id}")
      else:
        logger.warning(f"[DDB] User not found in table: {user_id}")
      
      return item
    except ClientError as e:
      logger.error(f"[DDB] Error getting user {user_id} from table {USERS_TABLE}: {e}")
      logger.error(f"[DDB] Error code: {e.response['Error']['Code']}, Message: {e.response['Error']['Message']}")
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
  def add_balance(user_id, amount, token='FACE', action='add funds', counter_party=None):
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
          ':ddb_flag': 1  # Number type for GSI
        },
        ReturnValues='ALL_NEW'
      )

      logger.info(f"Added {amount} {token} to user {user_id}. Old: {old_balance}, New: {new_balance}")

      # Record transaction
      TransactionManager.record_transaction(
        user_id=user_id,
        amount=amount,  # Positive for credit
        token=token,
        action=action,
        balance_after=new_balance,
        counter_party=counter_party
      )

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
  def deduct_balance(user_id, amount, token='FACE', action='deduct funds', counter_party=None):
    """Deduct balance from user account"""
    try:
      logger.info(f"[DDB] Deducting balance - table: {USERS_TABLE}, user_id: {user_id}, amount: {amount}, token: {token}")
      table = dynamodb.Table(USERS_TABLE)
      user = UserBalanceManager.get_user(user_id)

      if not user:
        logger.error(f"[DDB] User not found: {user_id}")
        return {'status': 'Error', 'message': 'User not found'}

      balance_field = 'balanceFace' if token == 'FACE' else 'balanceUsdt'
      old_balance = float(user.get(balance_field, 0)) if isinstance(user.get(balance_field, 0), Decimal) else user.get(balance_field, 0)
      
      logger.info(f"[DDB] Current balance: {old_balance}, Deducting: {amount}, Balance field: {balance_field}")

      if old_balance < amount:
        logger.warning(f"[DDB] Insufficient balance for user {user_id}. Balance: {old_balance}, Required: {amount}")
        return {'status': 'Error', 'message': f'Funds too low. Cannot deduct {amount} from account {user_id}'}

      new_balance = old_balance - amount

      update_params = {
        'Key': {'id': user_id},
        'UpdateExpression': f'SET {balance_field} = :new_balance, ddbBalance = :ddb_flag',
        'ConditionExpression': f'{balance_field} >= :amount',
        'ExpressionAttributeValues': {
          ':new_balance': Decimal(str(new_balance)),
          ':amount': Decimal(str(amount)),
          ':ddb_flag': 1  # Number type for GSI
        },
        'ReturnValues': 'ALL_NEW'
      }
      logger.info(f"[DDB] UpdateItem params: {update_params}")
      
      response = table.update_item(**update_params)

      logger.info(f"[DDB] Deducted {amount} {token} from user {user_id}. Old: {old_balance}, New: {new_balance}")

      # Record transaction
      TransactionManager.record_transaction(
        user_id=user_id,
        amount=-amount,  # Negative for debit
        token=token,
        action=action,
        balance_after=new_balance,
        counter_party=counter_party
      )

      return {
        'status': 'Ok',
        'accountId': user_id,
        'oldBalance': old_balance,
        'newBalance': new_balance
      }
    except ClientError as e:
      if e.response['Error']['Code'] == 'ConditionalCheckFailedException':
        logger.error(f"[DDB] Insufficient balance for user {user_id}")
        return {'status': 'Error', 'message': 'Insufficient balance'}
      else:
        logger.error(f"[DDB] Error deducting balance from user {user_id}: {e}")
        logger.error(f"[DDB] Error code: {e.response['Error']['Code']}, Message: {e.response['Error']['Message']}")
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
      logger.info(f"[DDB] Creating red packet in table: {RED_PACKET_TABLE}")
      logger.info(f"[DDB] Packet params - id: {packet_id}, creator: {creator_id}, group: {group_id}, amount: {amount}, count: {count}")
      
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
      
      logger.info(f"[DDB] PutItem - Item: {item}")

      table.put_item(Item=item)
      logger.info(f"[DDB] Successfully created red packet {packet_id}")

      return {'status': 'Ok', 'redPacket': item}
    except ClientError as e:
      logger.error(f"[DDB] Error creating red packet {packet_id} in table {RED_PACKET_TABLE}: {e}")
      logger.error(f"[DDB] Error code: {e.response['Error']['Code']}, Message: {e.response['Error']['Message']}")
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
