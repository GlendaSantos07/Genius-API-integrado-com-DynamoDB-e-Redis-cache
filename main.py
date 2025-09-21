from fastapi import FastAPI
from dotenv import load_dotenv
load_dotenv()

from config import GENIUS_API_TOKEN

if not GENIUS_API_TOKEN:
    raise RuntimeError("GENIUS_API_TOKEN env variable is required ")

app = FastAPI(title="Genius artists Top Songs API", version="1.0")

from route import router
app.include_router(router)