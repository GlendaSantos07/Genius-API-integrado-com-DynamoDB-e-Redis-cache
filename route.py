import json
import uuid

from fastapi import APIRouter, Query, HTTPException
from config import Artist
from typing import Optional
from dynamo_db import find_transaction_for_artist, delete_cache, time, get_cache_by_transaction, save_transaction_to_dynamodb, set_Cache, redis_client
from search_artist import search_artist_id, get_Artist_songs

router = APIRouter()

@router.get("/artist", response_model=Artist)
async def get_Artist_top_songs(name: str = Query(..., description="Artist name to search for"), cache: Optional[bool] = Query(None, description="Whether to keep/use cache. If cache=false, will clear cache and force refresh.")):
    """Pesquise um artista e retorne as 10 músicas mais populares.

    Lógica:
    1. Se existir um transaction do DynamoDB para este artista e o cache não for explicitamente falso, verifique o Redis.
    Se existirem dados em cache, retorne-os (cached=True).
    2. Caso contrário, chame a API do Genius para obter o ID do artista e as 10 músicas mais populares; salve o transaction no dynamoDB (novo UUIDv4) e armazene os resultados no Redis por 7 dias (a menos que cache=False tenha sido passado, caso em que o cache é limpo e keep_in_cache definido como falso no DynamoDB).
    """

    # procura por um transaction existente no cache
    existing_tx = find_transaction_for_artist(name)
    if existing_tx:
        transaction_id = existing_tx.get("transaction_id")

        if cache is False:
            await delete_cache(transaction_id)

            try:
                table.update_item(
                        Key={"transaction_id": transaction_id},
                        UpdateExpression="SET keep_in_cache = :k, timestamp = :t",
                        ExpressionAttributeValues={":k": False, ":t": int(time.time())}
                )
            except Exception:
                pass
        else:
            if existing_tx.get("keep_in_cache", True) is True:
                cached = await get_cache_by_transaction(transaction_id)
                if cached:
                    payload = json.loads(cached)
                    payload["cached"] = True
                    return payload
                
    # nao achou no cache, entao chama a api
    artist_id = search_artist_id(name)
    if not artist_id:
        raise HTTPException(status_code=404, detail="Artist not found on Genius")
    
    raw_songs = get_Artist_songs(artist_id, limit=10)
    songs=[]

    for s in raw_songs:
        songs.append({
            "id": s.get("id"),
            "title": s.get("title"),
            "url": s.get("url"),
            "full_url": s.get("full_url"),
        }
        )
    
    transaction_id = str(uuid.uuid4())
    keep = True if cache is not False else False

    try:
        save_transaction_to_dynamodb(transaction_id, name, keep_in_cache=keep)
    except Exception as error:
        raise HTTPException(status_code=500, detail=f"Error saving transaction: {error}")
    response_payload = {
        "transaction_id": transaction_id,
        "artist_name": name,
        "songs": songs,
        "cached": False
    }

    if keep:
        try:
            await set_Cache(transaction_id, response_payload)
        except Exception:
            pass
    return response_payload

@router.on_event("shutdown")
async def shutdown_event():
    await redis_client.close()