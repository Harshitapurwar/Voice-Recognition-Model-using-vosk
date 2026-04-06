# import customtkinter as ctk
# import threading

# from services.recorder import record_audio
# from services.embedding import get_embedding
# from services.matcher import find_match
# from services.voice_questions import collect_user_details
# from services.register import register_user
# from services.register import update_user_embedding
# from database.models import create_table

# create_table()

# ctk.set_appearance_mode("dark")

# app = ctk.CTk()
# app.title("Voice Recognition System")
# app.geometry("500x400")

# status_label = ctk.CTkLabel(app, text="Click to Speak", font=("Arial", 18))
# status_label.pack(pady=20)


# def recognize():
#     speak_btn.configure(state="disabled")
#     threading.Thread(target=process).start()


# def process():
#     status_label.configure(text="🎤 Listening...")
#     app.update()

#     audio_path = record_audio()
#     embedding = get_embedding(audio_path)

#     # result = find_match(embedding)

#     # if result is None:
#     #     user, score = None, 0
#     # else:
#     #     user, score = result
#     user, score = find_match(embedding)
    
#     if user:
#         update_user_embedding(user, embedding)

#         status_label.configure(
#             text=f"✅ Hi {user} ({score:.2f})"
#         )
#     else:
#         status_label.configure(text="❌ Unknown user\nRegistering...")
#         app.update()

#         data = collect_user_details()

#         status_label.configure(text="Saving voice...")
#         app.update()

#         name = register_user(data)

#         status_label.configure(text=f"✅ Registered {name}")

#     speak_btn.configure(state="normal")


# speak_btn = ctk.CTkButton(app, text="🎤 Speak (Hi Robo)", command=recognize)
# speak_btn.pack(pady=20)

# app.mainloop()

import customtkinter as ctk
import threading

from services.recorder import record_audio
from services.embedding import get_embedding
from services.matcher import find_match
from services.register import register_user, update_user_embedding
from database.models import create_table
create_table()
ctk.set_appearance_mode("dark")

app = ctk.CTk()
app.title("Voice Recognition System")
app.geometry("500x400")

status_label = ctk.CTkLabel(app, text="Click to Speak", font=("Arial", 18))
status_label.pack(pady=20)


def recognize():
    speak_btn.configure(state="disabled")
    threading.Thread(target=process).start()


def process():
    status_label.configure(text="🎤 Listening...")
    app.update()

    audio_path = record_audio(duration=5)
    embedding = get_embedding(audio_path)

    # user, score = find_match(embedding)
    result = find_match(embedding)

    if result is None:
        user, score = None, 0
        confidence = "LOW"
    else:
        user, score, confidence = result

    # 🔥 FIX: use score instead of only user
    # if user is not None:
    #     update_user_embedding(user, embedding)

    #     status_label.configure(
    #         text=f"✅ Hi {user} (score: {score:.2f})"
    #     )
    # else:
    #     status_label.configure(
    #     text=f"❌ Unknown / Confused (score: {score:.2f})"
    #     )
    if user is not None:
        if confidence == "HIGH":
            status_label.configure(
                text=f"✅ Hi {user} (score: {score:.2f})"
            )
        else:
            status_label.configure(
                text=f"⚠️ Hi {user}? (low confidence {score:.2f})"
            )

        update_user_embedding(user, embedding)

    else:
        status_label.configure(
            text=f"❌ Unknown (score: {score:.2f})"
        )
        app.update()

        # 🔥 SIMPLE INPUT (NO QUESTIONS)
        name = input("Enter your name to register: ")

        register_user_simple(name)

        status_label.configure(text=f"✅ Registered {name}")

    speak_btn.configure(state="normal")


def register_user_simple(name):
    from database.db import get_connection
    import pickle

    embeddings = []

    for i in range(3):
        print(f"Recording sample {i+1}")
        audio_path = record_audio(duration=5)
        emb = get_embedding(audio_path)
        embeddings.append(emb)

    blob = pickle.dumps(embeddings)

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO users (name, dob, org, role, unique_id, embedding_list)
    VALUES (?, ?, ?, ?, ?, ?)
    """, (name, "", "", "", "", blob))

    conn.commit()
    conn.close()


speak_btn = ctk.CTkButton(app, text="🎤 Speak", command=recognize)
speak_btn.pack(pady=20)

app.mainloop()