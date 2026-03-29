import os
import time
from groq import Groq
from gtts import gTTS
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

# Get API key from .env
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY or GROQ_API_KEY.strip() == "":
    raise ValueError("❌ GROQ_API_KEY not found! Please add it in your .env file.")

# Initialize Groq client
groq_client = Groq(api_key=GROQ_API_KEY)


# 🎤 AUDIO TO TEXT
def transcribe_audio(filepath):
    try:
        with open(filepath, "rb") as f:
            response = groq_client.audio.transcriptions.create(
                model="whisper-large-v3",   # Correct model for transcription
                file=f,
            )
        return response.text
    except Exception as e:
        print("❌ Audio transcription failed:", e)
        return None


# 🤖 GET ANSWER FROM LLM
def get_answer(question):
    try:
        response = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",   # Correct chat model
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a helpful agriculture chatbot for Indian farmers. "
                        "Answer in a simple, practical, and farmer-friendly way. "
                        "If needed, include crop tips, farming advice, and Indian agriculture context."
                    )
                },
                {
                    "role": "user",
                    "content": question
                }
            ],
            temperature=0.7,
            max_tokens=500
        )
        return response.choices[0].message.content
    except Exception as e:
        print("❌ LLM response failed:", e)
        return None


# ⌨️ TYPING EFFECT
def typing_effect(text, delay=0.02):
    for char in text:
        print(char, end='', flush=True)
        time.sleep(delay)
    print()


# 🔊 TEXT TO SPEECH
def text_to_speech(text, filename="response_audio"):
    try:
        tts = gTTS(text=text, lang="en")
        output_path = f"{filename}.mp3"
        tts.save(output_path)
        return output_path
    except Exception as e:
        print("❌ Text-to-speech failed:", e)
        return None


# 🚀 MAIN FUNCTION
def main():
    print("🌾 Welcome to Agriculture Chatbot 🌾")
    mode = input("Choose input type ('text' or 'audio'): ").strip().lower()

    if mode == 'text':
        question = input("Enter your question: ").strip()
        if not question:
            print("❌ Question cannot be empty.")
            return

    elif mode == 'audio':
        filepath = input("Enter the path to your audio file: ").strip()

        if not os.path.exists(filepath):
            print("❌ File not found.")
            return

        print("🎤 Transcribing audio...")
        question = transcribe_audio(filepath)

        if not question:
            print("❌ Could not transcribe audio.")
            return

        print(f"📝 Transcribed Text: {question}")

    else:
        print("❌ Invalid input type. Use 'text' or 'audio'.")
        return

    print("🤖 Getting response from LLM...")
    answer = get_answer(question)

    if not answer:
        print("❌ Failed to get response from chatbot.")
        return

    print("\n✅ Answer:\n")
    typing_effect(answer)

    print("\n🔊 Converting answer to speech...")
    audio_file = text_to_speech(answer)

    if audio_file:
        print(f"🎧 Voice saved to: {audio_file}")
    else:
        print("❌ Could not generate voice output.")


if __name__ == "__main__":
    main()