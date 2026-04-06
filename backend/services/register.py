import pickle
from services.recorder import record_audio
from services.embedding import get_embedding
from database.db import get_connection

def register_user(data):
    embeddings = []

    for i in range(3):
        print(f"Recording sample {i+1}")
        audio_path = record_audio()
        emb = get_embedding(audio_path)
        embeddings.append(emb)

    # avg_embedding = sum(embeddings) / len(embeddings)

    # blob = pickle.dumps(avg_embedding)
    blob = pickle.dumps(embeddings)   # store full list

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO users (name, dob, org, role, unique_id, embedding_list)
    VALUES (?, ?, ?, ?, ?, ?)
    """, (data["name"], data["dob"], data["org"], data["role"], data["unique"], blob))

    conn.commit()
    conn.close()

    return data["name"]

def update_user_embedding(name, new_embedding):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT embedding_list FROM users WHERE name = ?", (name,))
    row = cursor.fetchone()

    if not row:
        conn.close()
        return

    embeddings = pickle.loads(row[0])

    # ensure list
    if not isinstance(embeddings, list):
        embeddings = [embeddings]

    embeddings.append(new_embedding)

    # keep last 10 samples
    embeddings = embeddings[-10:]

    new_blob = pickle.dumps(embeddings)

    cursor.execute(
        "UPDATE users SET embedding_list = ? WHERE name = ?",
        (new_blob, name)
    )

    conn.commit()
    conn.close()