import argparse
import asyncio
import os
from openai import AsyncOpenAI
from app.config import settings

# Папка для сохранения данных
DATA_DIR = settings.service.DATA_DIR

client = AsyncOpenAI(api_key=settings.llm.OPENAI_API_KEY)

def find_all_files() -> list[str]:
    """
    Находит все текстовые файлы (.txt, .md) в папке data.
    """
    files = []
    try:
        for filename in os.listdir(DATA_DIR):
            path = os.path.join(DATA_DIR, filename)
            if os.path.isfile(path) and filename.lower().endswith((".txt", ".md")):
                files.append(path)
    except Exception as e:
        print(f"Ошибка поиска файлов: {e}")
    return files

async def upload_file(file_content) -> str:
    """
    Загружает текстовой файл в OpenAI (assistants).
    """
    try:
        result = await client.files.create(file=file_content, purpose="assistants")
        return result.id
    except Exception as e:
        print(f"Ошибка загрузки файла: {e}")
        raise

async def main(vector_store_id: str | None = None):
    # Ищем все текстовые файлы
    files = find_all_files()

    # Загружаем файлы в OpenAI
    remote_file_ids = []
    file_urls = []
    for file in files:
        try:
            with open(file, "rb") as file_content:
                file_id = await upload_file(file_content)
                remote_file_ids.append(file_id)
                file_content.seek(0)
                first_line = file_content.readline().decode("utf-8").strip()
                file_urls.append(first_line)
        except Exception as e:
            print(f"Ошибка обработки файла {file}: {e}")

    if not vector_store_id:
        # Если не указан store_id, создаем новый
        try:
            vector_store = await client.vector_stores.create(name="eora_knowledge_base")
            vector_store_id = vector_store.id
            print(f"Создан новый Vector Store {vector_store_id}")
        except Exception as e:
            print(f"Ошибка создания Vector Store: {e}")
            return
    else:
        print(f"Используется Vector Store {vector_store_id}")

    # Загружаем каждый файл в векторное хранилище
    for file_id, file_url in zip(remote_file_ids, file_urls):
        try:
            result = await client.vector_stores.files.create(
                vector_store_id=vector_store_id,
                file_id=file_id,
                attributes={"url": file_url},
            )
            print(
                f"Файл {file_id} добавлен в хранилище {vector_store_id}, статус {result.status}"
            )
        except Exception as e:
            print(f"Ошибка добавления файла {file_id} в Vector Store: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("-v", default=None, required=False)
    args = parser.parse_args()

    vector_store_id = args.v
    try:
        asyncio.run(main(vector_store_id))
    except Exception as e:
        print(f"Ошибка выполнения скрипта: {e}")
