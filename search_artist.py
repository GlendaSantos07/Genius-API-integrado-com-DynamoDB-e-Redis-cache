import requests
from config import GENIUS_BASE, GENIUS_API_TOKEN
from typing import List


def _gen_headers():
    return {"Authorization": f"Bearer {GENIUS_API_TOKEN}"}

def search_artist_id(artist_name: str):
    """
    Pesquise o ID de um artista pelo nome.
    usa o endpoint /search e inspeciona result.primary_artist em busca de valor.
    Se o valor exato não for encontrado, retorna o primeiro id primary_artist dos resultados.
    """

    url = f"{GENIUS_BASE}/search"
    params = {"q": artist_name}
    response = requests.get(url, headers=_gen_headers(), params=params, timeout=10)

    response.raise_for_status()
    data = response.json()
    hits = data.get("response", {}).get("hits", [])

    if not hits:
        return None
    
    for hit in hits:
        artist = hit.get("result", {}).get("primary_artist", {})
        
        if artist and artist.get("name", "").lower() in artist_name.lower():
            return artist.get("id")
    
    first = hits[0].get("result", {}).get("primary_artist", {})


    return first.get("id") if first else None

def get_Artist_songs(artist_id: int, limit: int = 10) -> List[dict]:
    """
    Lista músicas de artistas classificadas por popularidade.
    Retorna uma lista de dicionários de músicas (JSON bruto) até `limit` entradas
    """

    songs = []
    page = 1
    per_page = 50

    while len(songs) < limit:
        url = f"{GENIUS_BASE}/artists/{artist_id}/songs"
        params = {"sort": "popularity", "per_page": per_page, "page": page}
        response = requests.get(url, headers=_gen_headers(), params=params, timeout=10)

        response.raise_for_status()
        data = response.json()
        page_songs = data.get("response", {}).get("songs", [])

        if not page_songs:
            break

        songs.extend(page_songs)

        if not data.get("response", {}).get("next_page"):
            break
        page += 1

        if page > 5:
            break
    return songs[:limit]