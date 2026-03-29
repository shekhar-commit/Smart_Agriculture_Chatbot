import os
import json
import random
import string
from datetime import datetime
from flask import Flask, render_template, request, jsonify, url_for
from werkzeug.utils import secure_filename
from gtts import gTTS
from groq import Groq

app = Flask(__name__)

# ---------------------------
# CONFIG
# ---------------------------
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['ALLOWED_EXTENSIONS'] = {'webm', 'wav', 'mp3', 'm4a'}
HISTORY_FILE = "history.json"

# ---------------------------
# ADD YOUR GROQ API KEY HERE
# ---------------------------
groq_client = Groq(api_key="Paste your groq api key")


# ---------------------------
# HELPERS
# ---------------------------
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


def load_history():
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []


def save_history(question, answer, mode="text", language="Hindi"):
    history = load_history()
    history.append({
        "question": question,
        "answer": answer,
        "mode": mode,
        "language": language,
        "time": datetime.now().strftime("%d-%m-%Y %I:%M %p")
    })
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=4)


def transcribe_audio_groq(filepath):
    with open(filepath, "rb") as f:
        response = groq_client.audio.transcriptions.create(
            model="whisper-large-v3-turbo",
            file=f,
        )
        return response.text.strip()


def get_language_prompt(language):
    if language == "Hindi":
        return """
You are a smart agriculture chatbot for Indian farmers.

Rules:
1. Always answer in simple Hindi.
2. Answer should be easy for farmers to understand.
3. Use practical farming advice.
4. Keep answer clear and useful.
5. If useful, answer in short points.
6. Do not reply in English unless absolutely necessary.
"""

    elif language == "English":
        return """
You are a smart agriculture chatbot for Indian farmers.

Rules:
1. Always answer in simple English.
2. Keep the answer easy to understand.
3. Use practical farming advice.
4. Keep it clear, short, and useful.
5. If useful, answer in bullet points.
"""

    elif language == "Hinglish":
        return """
You are a smart agriculture chatbot for Indian farmers.

Rules:
1. Always answer in Hinglish (Hindi + English mixed, written in English letters).
2. Keep the answer very easy for farmers to understand.
3. Use practical farming advice.
4. Keep it simple, natural, and conversational.
5. If useful, answer in short points.
6. Example style: "Aap gehu me urea aur DAP ka sahi balance use karein."
"""

    return """
You are a smart agriculture chatbot for Indian farmers.
Always answer in simple Hindi.
"""


def get_answer_groq(question, language="Hindi"):
    system_prompt = get_language_prompt(language)

    response = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question}
        ],
        temperature=0.4
    )
    return response.choices[0].message.content.strip()


def text_to_audio(text, filename, language="Hindi"):
    # gTTS language handling
    if language == "English":
        tts_lang = "en"
    else:
        # Hindi + Hinglish dono ke liye Hindi voice better chalegi
        tts_lang = "hi"

    tts = gTTS(text=text, lang=tts_lang)
    audio_path = os.path.join("static/audio", f"{filename}.mp3")
    tts.save(audio_path)
    return audio_path


# ---------------------------
# ROUTES
# ---------------------------
@app.route('/')
def index():
    return render_template('index.html')


@app.route('/history', methods=['GET'])
def get_history():
    history = load_history()
    return jsonify(history[::-1])  # latest first


@app.route('/clear-history', methods=['POST'])
def clear_history():
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump([], f)
    return jsonify({"message": "History cleared successfully"})


@app.route('/chat', methods=['POST'])
def chat():
    try:
        question = request.form.get('text', '').strip()
        language = request.form.get('language', 'Hindi').strip()

        if not question:
            return jsonify({'text': 'कृपया कोई सवाल लिखें।'}), 400

        answer = get_answer_groq(question, language)
        save_history(question, answer, mode="text", language=language)

        voice_filename = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        text_to_audio(answer, voice_filename, language)

        return jsonify({
            'text': answer,
            'voice': url_for('static', filename='audio/' + voice_filename + '.mp3'),
            'language': language
        })

    except Exception as e:
        return jsonify({'text': f'Error: {str(e)}'}), 500


@app.route('/voice-chat', methods=['POST'])
def voice_chat():
    try:
        language = request.form.get('language', 'Hindi').strip()

        if 'audio' not in request.files:
            return jsonify({'text': 'कोई audio file नहीं मिली'}), 400

        audio = request.files['audio']

        if audio.filename == '':
            return jsonify({'text': 'कोई audio file select नहीं हुई'}), 400

        if audio and allowed_file(audio.filename):
            filename = secure_filename(audio.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            audio.save(filepath)

            transcription = transcribe_audio_groq(filepath)
            answer = get_answer_groq(transcription, language)

            save_history(transcription, answer, mode="voice", language=language)

            voice_filename = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
            text_to_audio(answer, voice_filename, language)

            # uploaded temp audio delete
            if os.path.exists(filepath):
                os.remove(filepath)

            return jsonify({
                'question': transcription,
                'text': answer,
                'voice': url_for('static', filename='audio/' + voice_filename + '.mp3'),
                'language': language
            })

        return jsonify({'text': 'Invalid audio file format'}), 400

    except Exception as e:
        return jsonify({'text': f'Error: {str(e)}'}), 500


# ---------------------------
# MAIN
# ---------------------------
if __name__ == '__main__':
    os.makedirs("uploads", exist_ok=True)
    os.makedirs("static/audio", exist_ok=True)

    if not os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump([], f)

    app.run(debug=True)