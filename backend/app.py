# from flask import Flask
# from routes.voice_routes import voice_bp
# from database.models import create_table

# app = Flask(__name__)

# # create DB table
# create_table()

# # register routes
# app.register_blueprint(voice_bp)

# if __name__ == "__main__":
#     app.run(debug=True)

from services.recorder import record_audio
from services.embedding import get_embedding
from services.matcher import find_best_match
from services.speech_to_text import transcribe_audio
from database.db import add_user
import shutil
import os

def enroll_new_user(name, audio_path, embedding):
    user_folder = f"storage/users/{name}"
    os.makedirs(user_folder, exist_ok=True)

    file_count = len(os.listdir(user_folder))
    new_path = f"{user_folder}/sample_{file_count}.wav"

    shutil.copy(audio_path, new_path)
    add_user(name, embedding)

    print(f"✅ User '{name}' enrolled successfully!")

def main():
    print("\n🎙️ Voice AI System")
    print("1. Enroll")
    print("2. Recognize")

    choice = input("Choose option: ")

    audio_path = record_audio()

    # 🔹 WHO is speaking
    embedding = get_embedding(audio_path)
    user, score = find_best_match(embedding)

    # 🔹 WHAT is spoken
    text = transcribe_audio(audio_path)

    print(f"\n🗣️ Speech: {text}")

    if user:
        print(f"✅ Recognized: {user} (confidence={score:.2f})")
    else:
        print("❌ Unknown user")

        if choice == "1":
            name = input("Enter name: ")
            enroll_new_user(name, audio_path, embedding)

        elif choice == "2":
            name = input("Register as new user? Enter name: ")
            enroll_new_user(name, audio_path, embedding)

if __name__ == "__main__":
    main()