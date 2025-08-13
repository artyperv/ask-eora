from app.config import settings
from openai.types.responses import ResponseOutputText

from app.services.llm_service import get_file_attributes


async def put_annotations(result: ResponseOutputText) -> str:
    text = result.text
    annotations = result.annotations

    # Filter only file_citation annotations
    annotations = [ann for ann in result.annotations if ann.type == "file_citation"]
    attributes = [
        await get_file_attributes(ann.file_id, settings.llm.SEARCH_VECTOR_STORE_ID)
        for ann in annotations
    ]

    # Map of index -> numbered link
    links = {}
    for i, (ann, attrs) in enumerate(zip(annotations, attributes), start=1):
        url = attrs.get("url")
        if not url or url == "":
            with open(
                f"{settings.service.DATA_DIR}/{ann.filename}", "rb"
            ) as file_content:
                url = file_content.readline().decode("utf-8").strip()
        links[ann.index] = f"[{i}]({url})"

    # Replace annotation index in text with link
    # We assume `index` points to a character position in `text`
    output_chars = []
    last_pos = 0
    for ann in sorted(annotations, key=lambda x: x.index):
        idx = ann.index
        output_chars.append(text[last_pos:idx])
        output_chars.append(links[idx])
        last_pos = idx
    output_chars.append(text[last_pos:])

    return "".join(output_chars)
