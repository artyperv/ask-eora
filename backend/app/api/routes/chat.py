from fastapi import APIRouter, HTTPException
from app.services.llm_service import ask_llm_with_search
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.context_builder import get_search_instructions
from app.config import settings
from app.utils.put_annotations import put_annotations

router = APIRouter()


@router.post("/", response_model=ChatResponse)
async def chat_endpoint(payload: ChatRequest):
    """
    Эндпоинт для общения с LLM через FastAPI.
    Формирует инструкции, отправляет запрос в LLM, возвращает ответ с аннотациями.
    """
    try:
        # Формируем инструкции для поиска
        instructions = get_search_instructions()

        # Запрашиваем LLM с контекстом
        response = await ask_llm_with_search(
            instructions,
            payload.question,
            [settings.llm.SEARCH_VECTOR_STORE_ID],
            payload.previous_response_id,
        )
        if not response:
            raise HTTPException(500, detail="LLM не вернул ответ")

        # Получаем сообщение и результат
        try:
            message = next(item for item in response.output if item.type == "message")
            result = next(item for item in message.content if item.type == "output_text")
        except Exception as e:
            raise HTTPException(500, detail=f"Ошибка парсинга ответа LLM: {e}")

        # Расставляем ссылки в ответе
        answer = await put_annotations(result)
        return ChatResponse(answer=answer, response_id=response.id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, detail=f"Внутренняя ошибка сервера: {e}")
