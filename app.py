import base64
import os
import subprocess
import tempfile
from flask import Flask, jsonify, render_template, request
from flask_cors import CORS
from worker import process_message, speech_to_text, text_to_speech

app = Flask(__name__)
CORS(app)


def convert_to_wav(input_path):
    wav_path = input_path + ".wav"
    subprocess.run(
        ["ffmpeg", "-y", "-i", input_path, "-ar", "16000", "-ac", "1", wav_path],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return wav_path


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/speech-to-text", methods=["POST"])
def stt_route():
    raw_bytes = request.get_data()
    if not raw_bytes:
        return jsonify({"text": "", "error": "No audio received"}), 400

    raw_path = None
    wav_path = None

    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".webm") as tmp:
            tmp.write(raw_bytes)
            raw_path = tmp.name

        try:
            wav_path = convert_to_wav(raw_path)
            transcript = speech_to_text(wav_path)
        except Exception:
            transcript = speech_to_text(raw_path)

        return jsonify({"text": transcript})
    finally:
        for path in (raw_path, wav_path):
            if path and os.path.exists(path):
                try:
                    os.remove(path)
                except OSError:
                    pass


@app.route("/process-message", methods=["POST"])
def process_message_route():
    data = request.get_json(silent=True) or {}
    user_text = (data.get("userMessage") or data.get("text") or data.get("message") or "").strip()
    voice = data.get("voice") or ""

    if not user_text:
        return jsonify({
            "openaiResponseText": "Please enter or speak a message.",
            "openaiResponseSpeech": "",
        })

    reply = process_message(user_text)
    tts_lang = "ar" if voice.lower().startswith("ar") else "en"
    audio_bytes = text_to_speech(reply, lang=tts_lang)
    audio_b64 = base64.b64encode(audio_bytes).decode("utf-8") if audio_bytes else ""

    return jsonify({
        "openaiResponseText": reply,
        "openaiResponseSpeech": audio_b64,
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)