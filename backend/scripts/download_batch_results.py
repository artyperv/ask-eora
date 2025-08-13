import argparse
import asyncio
import json
import os
from openai import AsyncOpenAI
from app.config import settings

from scripts.load_pages import load_urls

# Папка для сохранения данных
DATA_DIR = settings.service.DATA_DIR
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
URLS_FILE = os.path.join(BASE_DIR, "..", "urls.txt")

client = AsyncOpenAI(api_key=settings.llm.OPENAI_API_KEY)


async def download_batch_results(batch_id: str) -> str | None:
    """
    Загружает JSONL с ответами от LLM по batch_id.
    """
    print(f"Downloading results for batch_id: {batch_id}")
    try:
        batch = await client.batches.retrieve(batch_id)
        if batch.status != "completed" or batch.output_file_id is None:
            print(f"Batch status: {batch.status}")
            return None

        output_file_id = batch.output_file_id
        response = await client.files.content(output_file_id)
        raw_bytes = await response.aread()
        jsonl_file_path = os.path.join(DATA_DIR, f"{batch_id}_output.jsonl")

        with open(jsonl_file_path, "wb") as f:
            f.write(raw_bytes)

        print(f"Saved raw JSONL to {jsonl_file_path}")
        return jsonl_file_path
    except Exception as e:
        print(f"Ошибка при загрузке batch-результатов: {e}")
        return None


async def save_pages(results: str):
    """
    Сохраняет ответы от LLM в отдельные файлы по custom_id.
    """
    urls = load_urls(URLS_FILE)
    try:
        with open(results, "r", encoding="utf-8") as f:
            for line, url in zip(f, urls):
                try:
                    item = json.loads(line)
                    filename = os.path.join(DATA_DIR, f"{item['custom_id']}.txt")
                    with open(filename, "w", encoding="utf-8") as out_file:
                        out_file.write(
                            url
                            + "\n"
                            + item["response"]["body"]["choices"][0]["message"]["content"]
                        )
                    print(f"Saved {filename}")
                except Exception as e:
                    print(f"Ошибка при сохранении файла для {url}: {e}")
        print("All pages saved.")
    except Exception as e:
        print(f"Ошибка при чтении результатов: {e}")


async def main(batch_id):
    results_path = await download_batch_results(batch_id)
    if not results_path:
        return
    await save_pages(results_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("batch_id")
    args = parser.parse_args()
    try:
        asyncio.run(main(args.batch_id))
    except Exception as e:
        print(f"Ошибка выполнения скрипта: {e}")
