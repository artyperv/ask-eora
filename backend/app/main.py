from fastapi import FastAPI

from app.api.main import api_router
from app.config import settings

DEBUG = settings.DEBUG

API_PREFIX = settings.service.API_PREFIX
OPENAPI_URL = f"{API_PREFIX}/openapi.json" if DEBUG else None
DOCS_URL = f"{API_PREFIX}/docs" if DEBUG else None
REDOC_URL = f"{API_PREFIX}/redocs" if DEBUG else None

app = FastAPI(
    title="AskEora",
    version="1.0",
    openapi_url=OPENAPI_URL,
    docs_url=DOCS_URL,
    redoc_url=REDOC_URL,
)

app.include_router(api_router, prefix=settings.service.API_PREFIX)


@app.get("/")
async def root():
    return {"message": "AskEora API is running"}
