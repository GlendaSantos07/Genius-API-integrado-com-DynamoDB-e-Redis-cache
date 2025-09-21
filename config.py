import os
from pydantic import BaseModel
from typing import List, Optional

GENIUS_API_TOKEN = os.getenv("GENIUS_API_TOKEN")
DYNAMODB_TABLE = os.getenv("DYNAMODB_TABLE")
AWS_REGION = os.getenv("AWS_REGION")
REDIS_URL = os.getenv("REDIS_URL")
AWS_ACCESS_KEY_ID = os.getenv("REDIS_URL")
AWS_SECRET_ACCESS_KEY = os.getenv("REDIS_URL")

GENIUS_BASE = "https://api.genius.com"
CACHE_TTL_SECONDS = 7 * 24 * 3600

class Song(BaseModel):
    id: int
    title: str
    url: Optional[str]
    full_title: Optional[str]

class Artist(BaseModel):
    transaction_id: int
    artist_name: str
    song: List[Song]
    cached: bool = False