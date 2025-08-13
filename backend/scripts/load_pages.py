import asyncio
import os
from typing import List

import httpx
from bs4 import BeautifulSoup
from openai import AsyncOpenAI
from app.config import settings

# Папка для сохранения данных
DATA_DIR = settings.service.DATA_DIR
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
URLS_FILE = os.path.join(BASE_DIR, "..", "urls.txt")

# Инициализация клиента OpenAI
client = AsyncOpenAI(api_key=settings.llm.OPENAI_API_KEY)


async def clean_text_with_ai(raw_text: str) -> str:
    """
    Очищает текст от ненужных элементов (меню, футеры) с помощью LLM.
    """
    prompt = f"""
    Вот текст страницы сайта. Удали всё, что относится к навигации, меню, подвалу сайта, контактам и лишнему форматированию.
    Оставь только основной контент страницы, связанный с проектами, продуктами или кейсами компании EORA.

    Текст:
    {raw_text}
    """
    try:
        response = await client.chat.completions.create(
            model=settings.llm.MODEL_NAME,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
        )
        content = response.choices[0].message.content if response.choices and response.choices[0].message and response.choices[0].message.content else None
        if content is not None:
            return content.strip()
        else:
            print("AI не вернул текст для очистки.")
            return ""
    except Exception as e:
        print(f"Ошибка при очистке текста AI: {e}")
        return ""


def load_urls(filename: str) -> List[str]:
    """
    Загружает список URL из файла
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
    Оставляет только текст из html-разметки
    """
    soup = BeautifulSoup(html, "html.parser")
    return soup.get_text(separator="\n", strip=True)


async def save_pages(urls: List[str]):
    """
    Сохраняет очищенные страницы в отдельные файлы
    """
    async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
        for i, url in enumerate(urls, start=1):
            try:
                html = await fetch_page(client, url)
                raw_text = html_to_text(html)
                text = await clean_text_with_ai(raw_text)

                filename_txt = os.path.join(DATA_DIR, f"page_{i}.txt")
                with open(filename_txt, "w", encoding="utf-8") as f_txt:
                    f_txt.write(url + "\n" + text)
                print(f"Сохранено {url} как page_{i}.txt")
            except Exception as e:
                print(f"Ошибка загрузки или сохранения {url}: {e}")


if __name__ == "__main__":
    urls = load_urls(URLS_FILE)
    print(f"Загружено {len(urls)} URL из {URLS_FILE}")
    try:
        asyncio.run(save_pages(urls))
    except Exception as e:
        print(f"Ошибка выполнения скрипта: {e}")
