from fastapi import APIRouter

from app.api.routes import chat

# Главный API роутер
api_router = APIRouter()

# Добавление маршрутов из различных модулей
api_router.include_router(chat.router, prefix="/chat", tags=["chat"])
