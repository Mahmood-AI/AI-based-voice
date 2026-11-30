import io
import os
import time
import requests
from dotenv import load_dotenv
from gtts import gTTS
import speech_recognition as sr

load_dotenv(override=True)

import re

def clean_text(text):
    if not text:
        return ""
    # Remove lines that are only decorative characters or whitespace
    text = re.sub(r"^\s*\|?[\s\-:|]+\|?\s*$", "", text, flags=re.MULTILINE)
    text = text.replace("|", " ").replace("*", "").replace("#", "")
    text = re.sub(r"\s{2,}", " ", text).strip()
    return text

def process_message(user_message):
    start_time = time.time()
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        return "GROQ_API_KEY is missing in .env."

    model_name = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model_name,
        "messages": [
            {
                "role": "system",
                "content": (
    "You are a helpful AI voice assistant. "
    "Reply in plain text only. Do not use Markdown, tables, pipes (|), "
    "asterisks (*), or decorative dashes. Keep replies natural, clear, and concise."
),
            },
            {"role": "user", "content": user_message},
        ],
        "temperature": 0.7,
        "max_tokens": 250,
    }

    for attempt in range(2):
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=15)
            response.raise_for_status()
            reply = response.json()["choices"][0]["message"]["content"].strip()
            print(f"Groq responded in {time.time() - start_time:.2f}s")
            return reply
        except requests.exceptions.RequestException as e:
            print(f"Groq attempt {attempt + 1} failed: {e}")
            if attempt == 0:
                time.sleep(0.5)
                continue
            return "Sorry, I could not connect to the AI service."


def speech_to_text(audio_path, language="en-US"):
    recognizer = sr.Recognizer()
    try:
        with sr.AudioFile(audio_path) as source:
            audio_data = recognizer.record(source)
        return recognizer.recognize_google(audio_data, language=language).strip()
    except sr.UnknownValueError:
        return ""
    except Exception as e:
        print(f"STT error: {e}")
        return ""


def text_to_speech(text, lang="en"):
    if not text or not text.strip():
        return b""
    try:
        buf = io.BytesIO()
        gTTS(text=text.strip(), lang=lang).write_to_fp(buf)
        buf.seek(0)
        return buf.read()
    except Exception as e:
        print(f"TTS error: {e}")
        return b""