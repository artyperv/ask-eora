from app.config import settings
from openai import AsyncOpenAI
from openai.types.responses import Response

# Инициализация клиента OpenAI
client = AsyncOpenAI(api_key=settings.llm.OPENAI_API_KEY)


async def ask_llm_with_search(
    instructions: str,
    query: str,
    vector_store_ids: list[str],
    previous_response_id: str | None = None,
) -> Response | None:
    """
    Отправка готового промпта в LLM с поиском.
    """
    try:
        response = await client.responses.create(
            model="gpt-4.1",
            input=query,
            instructions=instructions,
            previous_response_id=previous_response_id,
            tools=[{"type": "file_search", "vector_store_ids": vector_store_ids}],
        )
        return response
    except Exception as e:
        print(f"Ошибка при запросе к LLM: {e}")
        return None


async def get_file_attributes(
    file_id: str, vector_store_id: str
) -> dict[str, str | float | bool]:
    """
    Получение attributes файла из векторного хранилища.
    """
    try:
        response = await client.vector_stores.files.retrieve(
            file_id=file_id, vector_store_id=vector_store_id
        )
        return response.attributes or {}
    except Exception as e:
        print(f"Ошибка получения атрибутов файла: {e}")
        return {}
