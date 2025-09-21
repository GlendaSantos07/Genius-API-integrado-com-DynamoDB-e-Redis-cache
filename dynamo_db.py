import boto3
import boto3.dynamodb
import boto3.dynamodb.conditions

from botocore.exceptions import ClientError
from config import DYNAMODB_TABLE, AWS_REGION, REDIS_URL, CACHE_TTL_SECONDS, AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY
from typing import Optional

import redis.asyncio as redis
import time
import json


dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION, aws_access_key_id=AWS_ACCESS_KEY_ID, aws_secret_key=AWS_SECRET_ACCESS_KEY)

try:
    table=dynamodb.Table(DYNAMODB_TABLE)
except Exception as error:
    raise RuntimeError(f"Error accessing DynamoDB table: {DYNAMODB_TABLE} - {error}")

redis_client = redis.from_url(REDIS_URL, decode_responses=True)

def save_transaction_to_dynamodb(transaction_id: str, artist_name: str, keep_in_cache: bool):

    item = {
        "transaction_id": transaction_id,
        "artist_name": artist_name,
        "keep_in_cache": keep_in_cache,
        "timestamp": int(time.time())
    }

    try:
        table.put_item(Item=item)
    except ClientError as error:
        raise RuntimeError(f"Error saving to DynamoDB: {error}")
    

def find_transaction_for_artist(artist_name: str) -> Optional[dict]:
    """Tenta encontrar uma transação para o artista fornecido.
    """

    try:
        response = table.query(
            IndexName="artist_name-index",
            KeyConditionExpression=boto3.dynamodb.conditions.Key("artist_name").eq(artist_name),
            ScanIndexForward=False,
            Limit=1,
        )

        items = response.get("Items", [])
        if items:
            return items[0]
        
    except Exception:
        pass

    try:
        response = table.scan(
            FilterExpression=boto3.dynamodb.conditions.Attr("artist_name").eq(artist_name),
            Limit=1,
        )

        items = response.get("Items", [])
        if items:
            return items[0]
        
    except Exception as error:
        return None
    
    return None

async def get_cache_by_transaction(transaction_id: str) -> Optional[str]:
    key = f"genius:transaction:{transaction_id}"
    val = await redis_client.get(key)

    return val

async def set_Cache(transaction_id: str, payload: dict, ttl: int = CACHE_TTL_SECONDS):
    key = f"genius:transaction:{transaction_id}"
    await redis_client.set(key, json.dumps(payload), ex=ttl)


async def delete_cache(transaction_id: str):
    key = f"genius:transaction:{transaction_id}"
    await redis_client.delete(key)

    