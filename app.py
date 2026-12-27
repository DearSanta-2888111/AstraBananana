"""Сайт для бота. Положите рядом с astra_banana_bot.py.

pip install -U streamlit openai google-genai
streamlit run app.py
"""
import json
from pathlib import Path

import os
import streamlit as st

import astra_banana_bot as bot

st.set_page_config(page_title="Astra + Banana", page_icon="🍌")
st.title("🍌 Astra + Nano Banana")

password = os.environ.get("APP_PASSWORD")
if not password or st.text_input("Пароль", type="password") != password:
    st.stop()

state = st.session_state
state.setdefault("messages", [])
state.setdefault("previous_id", None)

if st.sidebar.button("Новый чат"):
    state.messages = []
    state.previous_id = None


def show(msg):
    with st.chat_message(msg["role"]):
        st.markdown(msg["text"])
        for path in msg.get("images", []):
            st.image(path)
            st.download_button("Скачать", Path(path).read_bytes(),
                               file_name=Path(path).name, key=path + msg["role"])


def ask(text):
    images = []
    params = {"model": bot.CHAT_MODEL, "instructions": bot.SYSTEM, "tools": bot.TOOLS}
    response = bot.gpt.responses.create(
        input=text, previous_response_id=state.previous_id, **params)

    while calls := [i for i in response.output if i.type == "function_call"]:
        outputs = []
        for call in calls:
            try:
                result = bot.generate_image(**json.loads(call.arguments))
                if result.startswith("Картинка сохранена в "):
                    images.append(result.removeprefix("Картинка сохранена в "))
            except Exception as e:
                result = f"Ошибка: {e}"
            outputs.append({"type": "function_call_output",
                            "call_id": call.call_id, "output": result})
        response = bot.gpt.responses.create(
            input=outputs, previous_response_id=response.id, **params)

    state.previous_id = response.id
    return response.output_text, images


for message in state.messages:
    show(message)

prompt = st.chat_input("Напишите сообщение", accept_file=True,
                       file_type=["png", "jpg", "jpeg"])
if prompt:
    text, shown, uploaded = prompt.text, prompt.text, []
    if prompt.files:
        file = prompt.files[0]
        bot.OUT_DIR.mkdir(exist_ok=True)
        path = bot.OUT_DIR / Path(file.name).name
        path.write_bytes(file.getvalue())
        uploaded = [str(path)]
        text += f"\n(Пользователь загрузил картинку: {path})"

    user = {"role": "user", "text": shown, "images": uploaded}
    state.messages.append(user)
    show(user)

    try:
        with st.spinner("Думаю..."):
            answer, images = ask(text)
        reply = {"role": "assistant", "text": answer, "images": images}
        state.messages.append(reply)
        show(reply)
    except Exception as e:
        st.error(f"Ошибка: {e}")
