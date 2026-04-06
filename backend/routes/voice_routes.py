from flask import Blueprint, request, jsonify
import pickle

from services.recorder import record_audio
from services.embedding import get_embedding
from services.matcher import find_match
from database.db import get_connection

voice_bp = Blueprint("voice", __name__)

# 🔵 STEP 1: Identify user first
@voice_bp.route("/identify", methods=["GET"])
def identify():
    audio_path = record_audio()
    embedding = get_embedding(audio_path)

    user, score = find_match(embedding)

    if user:
        return jsonify({
            "status": "known",
            "message": f"Hi {user}, how can I help you?",
            "confidence": float(score)
        })
    else:
        return jsonify({
            "status": "unknown",
            "message": "I don't recognize you. Let's get you registered."
        })


# 🔴 STEP 2: Register new user
@voice_bp.route("/register", methods=["POST"])
def register():
    data = request.json

    name = data["name"]
    dob = data["dob"]
    org = data["org"]
    role = data["role"]
    unique_id = data["unique"]

    embeddings = []

    # take 3 samples
    for i in range(3):
        print(f"\nRecording sample {i+1}")
        audio_path = record_audio()
        emb = get_embedding(audio_path)
        embeddings.append(emb)

    avg_embedding = sum(embeddings) / len(embeddings)

    blob = pickle.dumps(avg_embedding)

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO users (name, dob, org, role, unique_id, embedding)
    VALUES (?, ?, ?, ?, ?, ?)
    """, (name, dob, org, role, unique_id, blob))

    conn.commit()
    conn.close()

    return jsonify({
        "status": "registered",
        "message": f"Registration complete. Hi {name}!"
    })