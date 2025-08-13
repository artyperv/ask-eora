import asyncio
import os
from typing import List

import httpx
from bs4 import BeautifulSoup
from openai import AsyncOpenAI
from app.config import settings
import json

# Папка для сохранения данных
DATA_DIR = settings.service.DATA_DIR
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
URLS_FILE = os.path.join(BASE_DIR, "..", "urls.txt")

client = AsyncOpenAI(api_key=settings.llm.OPENAI_API_KEY)


async def upload_batch_file(file_path: str) -> str:
    """
    Загружает JSONL с запросами к LLM.
    """
    try:
        with open(file_path, "rb") as f:
            response = await client.files.create(
                file=f,
                purpose="batch",
            )
        return response.id
    except Exception as e:
        print(f"Ошибка загрузки batch-файла: {e}")
        raise


async def create_batch(input_file_id: str) -> str:
    """
    Создает batch запрос.
    """
    try:
        response = await client.batches.create(
            completion_window="24h",
            endpoint="/v1/chat/completions",
            input_file_id=input_file_id,
        )
        return response.id
    except Exception as e:
        print(f"Ошибка создания batch: {e}")
        raise


def load_urls(filename: str) -> List[str]:
    """
    Читает файл txt с ссылками
    """
    try:
        with open(filename, "r", encoding="utf-8") as f:
            return [line.strip() for line in f if line.strip() and not line.startswith("#")]
    except Exception as e:
        print(f"Ошибка чтения файла ссылок: {e}")
        return []


async def fetch_page(client: httpx.AsyncClient, url: str) -> str:
    """
    Загружает страницу по url
    """
    try:
        response = await client.get(url)
        response.raise_for_status()
        return response.text
    except Exception as e:
        print(f"Ошибка загрузки страницы {url}: {e}")
        return ""


def html_to_text(html: str) -> str:
    """
    Сохраняет из html разметки только текст
    """
    soup = BeautifulSoup(html, "html.parser")
    return soup.get_text(separator="\n", strip=True)


async def generate_promts_from_urls(urls: List[str]):
    """
    Загружает все ссылки, создает список из промтов для контента каждого url (отчистка текста от ненужной шаблонной информации)
    """
    batch_requests = []
    async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
        for i, url in enumerate(urls, start=1):
            try:
                # Загружаем страницу, редиректы включены
                html = await fetch_page(client, url)
                # Сохраняем только текст
                raw_text = html_to_text(html)

                # Создаем промт на отчистку текста
                batch_request = {
                    "custom_id": f"page_{i}",
                    "method": "POST",
                    "url": "/v1/chat/completions",
                    "metadata": {"url": url},
                    "body": {
                        "model": settings.llm.MODEL_NAME,
                        "messages": [
                            {
                                "role": "system",
                                "content": "Вот текст страницы сайта. Удали всё, что относится к навигации, меню, подвалу сайта, контактам и лишнему форматированию. Оставь только основной контент страницы, связанный с проектами, продуктами или кейсами компании EORA.",
                            },
                            {"role": "user", "content": raw_text},
                        ],
                        "temperature": 0.0,
                    },
                }
                batch_requests.append(batch_request)

                print(f"Загружена {url}")
            except Exception as e:
                print(f"Ошибка обработки {url}: {e}")

    return batch_requests


async def main(urls):
    print(f"Получено {len(urls)} URL")
    # Загружаем все ссылки и создаем промты для их отчистки
    promts = await generate_promts_from_urls(urls)

    # Сохраняем JSONL с batch запросом
    batch_file_path = os.path.join(DATA_DIR, "batch.jsonl")
    try:
        with open(batch_file_path, "w", encoding="utf-8") as batch_file:
            for request in promts:
                batch_file.write(json.dumps(request, ensure_ascii=False) + "\n")
        print(f"Batch requests saved to: {batch_file_path}")
    except Exception as e:
        print(f"Ошибка сохранения batch-файла: {e}")
        return

    # Загружаем JSONL с batch запросом
    try:
        batch_file_id = await upload_batch_file(batch_file_path)
        print(f"Batch file id: {batch_file_id}")
        # Запускаем batch запрос, в ответ получаем его id.
        batch_id = await create_batch(batch_file_id)
        print(f"Batch id: {batch_id}")
        print("Для проверки результатов запустите:")
        print(f"python3 scripts/download_results.py {batch_id}")
    except Exception as e:
        print(f"Ошибка загрузки или создания batch: {e}")


if __name__ == "__main__":
    urls = load_urls(URLS_FILE)
    try:
        asyncio.run(main(urls))
    except Exception as e:
        print(f"Ошибка выполнения скрипта: {e}")
