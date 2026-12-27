"""Чат-бот: GPT-6.3 Astra (текст) + Nano Banana 3 (картинки).

Установка:  pip install -U openai google-genai
Ключи:      переменные окружения OPENAI_API_KEY и GEMINI_API_KEY
Запуск:     python astra_banana_bot.py
"""
import base64
import json
import time
from pathlib import Path

from google import genai
from openai import OpenAI

CHAT_MODEL = "gpt-6.3-astra"
IMAGE_MODEL = "gemini-nano-banana-3"
OUT_DIR = Path("images")

gpt = OpenAI()
banana = genai.Client()

TOOLS = [{
    "type": "function",
    "name": "generate_image",
    "description": "Создаёт новую картинку или редактирует существующую.",
    "parameters": {
        "type": "object",
        "properties": {
            "prompt": {"type": "string", "description": "Подробное описание"},
            "source_path": {
                "type": "string",
                "description": "Путь к картинке для редактирования, если нужно",
            },
        },
        "required": ["prompt"],
    },
}]

SYSTEM = (
    "Ты полезный ассистент. Отвечай на языке пользователя. "
    "Если нужна картинка или правка картинки, вызывай generate_image."
)


def generate_image(prompt: str, source_path: str | None = None) -> str:
    data = prompt
    if source_path:
        src = Path(source_path)
        mime = "image/jpeg" if src.suffix.lower() in (".jpg", ".jpeg") else "image/png"
        data = [
            {"type": "text", "text": prompt},
            {"type": "image", "mime_type": mime,
             "data": base64.b64encode(src.read_bytes()).decode()},
        ]

    result = banana.interactions.create(model=IMAGE_MODEL, input=data)
    if not result.output_image:
        return f"Картинка не создана. Ответ модели: {result.output_text}"

    OUT_DIR.mkdir(exist_ok=True)
    ext = "jpg" if result.output_image.mime_type == "image/jpeg" else "png"
    path = OUT_DIR / f"img_{time.time_ns()}.{ext}"
    path.write_bytes(base64.b64decode(result.output_image.data))
    print(f"[картинка сохранена: {path}]")
    return f"Картинка сохранена в {path}"


def ask(text: str, previous_id: str | None) -> str:
    params = {"model": CHAT_MODEL, "instructions": SYSTEM, "tools": TOOLS}
    response = gpt.responses.create(
        input=text, previous_response_id=previous_id, **params
    )

    while True:
        calls = [item for item in response.output if item.type == "function_call"]
        if not calls:
            break

        outputs = []
        for call in calls:
            try:
                result = generate_image(**json.loads(call.arguments))
            except Exception as e:
                result = f"Ошибка: {e}"
                print(result)
            outputs.append({
                "type": "function_call_output",
                "call_id": call.call_id,
                "output": result,
            })

        response = gpt.responses.create(
            input=outputs, previous_response_id=response.id, **params
        )

    print(f"\nБот: {response.output_text}\n")
    return response.id


def main():
    print("Бот готов. /new - новый чат, /exit - выход.")
    previous_id = None
    while True:
        text = input("Ты: ").strip()
        if text == "/exit":
            break
        if text == "/new":
            previous_id = None
            continue
        if not text:
            continue
        try:
            previous_id = ask(text, previous_id)
        except Exception as e:
            print(f"Ошибка: {e}")


if __name__ == "__main__":
    main()
