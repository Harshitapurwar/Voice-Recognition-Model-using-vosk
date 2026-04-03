

"""
memory/database.py — SQLite face memory database
"""

import os
import json
import sqlite3
import threading
import numpy as np
from datetime import datetime


DB_PATH = os.path.join("store", "face_memory.db")

_local = threading.local()
_lock = threading.RLock()


# -------------------------------------------------
# Connection
# -------------------------------------------------

def _conn():

    if not hasattr(_local, "conn"):

        os.makedirs("store", exist_ok=True)

        conn = sqlite3.connect(DB_PATH, check_same_thread=False)

        conn.row_factory = sqlite3.Row

        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")

        _local.conn = conn

        _init_schema(conn)

    return _local.conn


def _init_schema(conn):

    conn.executescript("""

    CREATE TABLE IF NOT EXISTS persons(

        person_id TEXT PRIMARY KEY,
        display_name TEXT,
        created_at TEXT,
        first_seen TEXT,
        last_seen TEXT,
        visit_count INTEGER DEFAULT 0

    );

    CREATE TABLE IF NOT EXISTS embeddings(

        id INTEGER PRIMARY KEY AUTOINCREMENT,
        person_id TEXT,
        angle TEXT,
        vector BLOB,
        captured_at TEXT,
        blur_score REAL

    );

    CREATE INDEX IF NOT EXISTS idx_person
    ON embeddings(person_id);

    """)

    conn.commit()


# -------------------------------------------------
# Vector helpers
# -------------------------------------------------

def _vec_to_blob(v):

    v = v / (np.linalg.norm(v) + 1e-9)

    return v.astype(np.float32).tobytes()


def _blob_to_vec(b):

    return np.frombuffer(b, dtype=np.float32).copy()


# -------------------------------------------------
# Person queries
# -------------------------------------------------

def get_all_persons():

    rows = _conn().execute(
        "SELECT * FROM persons ORDER BY person_id"
    ).fetchall()

    return [dict(r) for r in rows]


def get_person(pid):

    row = _conn().execute(
        "SELECT * FROM persons WHERE person_id=?",
        (pid,)
    ).fetchone()

    return dict(row) if row else None


def get_angles_for_person(pid):

    rows = _conn().execute(
        "SELECT DISTINCT angle FROM embeddings WHERE person_id=?",
        (pid,)
    ).fetchall()

    return {r["angle"] for r in rows}


def count_embeddings_for_person(pid):

    row = _conn().execute(
        "SELECT COUNT(*) as n FROM embeddings WHERE person_id=?",
        (pid,)
    ).fetchone()

    return row["n"]


# -------------------------------------------------
# Load embeddings
# -------------------------------------------------

def load_all_embeddings():

    rows = _conn().execute(
        "SELECT person_id, angle, vector FROM embeddings"
    ).fetchall()

    if not rows:
        return [], [], []

    embeddings = []
    person_ids = []
    angles = []

    for r in rows:

        embeddings.append(_blob_to_vec(r["vector"]))
        person_ids.append(r["person_id"])
        angles.append(r["angle"])

    return embeddings, person_ids, angles


# -------------------------------------------------
# Face matching
# -------------------------------------------------

def find_best_match(query, threshold=0.70, embeddings=None, person_ids=None):

    if embeddings is None:

        embeddings, person_ids, _ = load_all_embeddings()

    if not embeddings:
        return None, 0.0

    query = query / (np.linalg.norm(query) + 1e-9)

    emb_matrix = np.array(embeddings, dtype=np.float32)

    emb_matrix /= np.linalg.norm(
        emb_matrix, axis=1, keepdims=True
    ) + 1e-9

    scores = emb_matrix @ query

    best_scores = {}

    for pid, score in zip(person_ids, scores):

        if pid not in best_scores or score > best_scores[pid]:

            best_scores[pid] = float(score)

    best_pid = max(best_scores, key=best_scores.get)

    best_score = best_scores[best_pid]

    if best_score >= threshold:

        return best_pid, best_score

    return None, best_score


# -------------------------------------------------
# Embedding storage
# -------------------------------------------------

MAX_EMBEDDINGS_PER_ANGLE = 5
MAX_EMBEDDINGS_PER_PERSON = 30


def add_embedding(pid, angle, embedding, blur_score=0.0):

    with _lock:

        conn = _conn()

        total = count_embeddings_for_person(pid)

        if total >= MAX_EMBEDDINGS_PER_PERSON:
            return False

        rows = conn.execute(

            """
            SELECT id FROM embeddings
            WHERE person_id=? AND angle=?
            ORDER BY id ASC
            """,

            (pid, angle)

        ).fetchall()

        if len(rows) >= MAX_EMBEDDINGS_PER_ANGLE:

            conn.execute(
                "DELETE FROM embeddings WHERE id=?",
                (rows[0]["id"],)
            )

        conn.execute(

            """
            INSERT INTO embeddings
            (person_id, angle, vector, captured_at, blur_score)
            VALUES (?, ?, ?, ?, ?)
            """,

            (
                pid,
                angle,
                _vec_to_blob(embedding),
                datetime.now().isoformat(timespec="seconds"),
                blur_score
            )
        )

        conn.commit()

        return True


# -------------------------------------------------
# Person management
# -------------------------------------------------

def register_person(pid, name=""):

    with _lock:

        now = datetime.now().isoformat(timespec="seconds")

        try:

            _conn().execute(

                """
                INSERT INTO persons
                (person_id, display_name, created_at, first_seen, last_seen)
                VALUES (?, ?, ?, ?, ?)
                """,

                (pid, name or pid, now, now, now)

            )

            _conn().commit()

            return True

        except sqlite3.IntegrityError:

            return False


def update_visit(pid):

    with _lock:

        now = datetime.now().isoformat(timespec="seconds")

        _conn().execute(

            """
            UPDATE persons
            SET visit_count = visit_count + 1,
                last_seen = ?
            WHERE person_id = ?
            """,

            (now, pid)

        )

        _conn().commit()


# -------------------------------------------------
# UI helpers
# -------------------------------------------------

def rename_person_db(old_id, new_id):

    with _lock:

        conn = _conn()

        try:

            conn.execute(
                "UPDATE embeddings SET person_id=? WHERE person_id=?",
                (new_id, old_id)
            )

            conn.execute(
                "UPDATE persons SET person_id=? WHERE person_id=?",
                (new_id, old_id)
            )

            conn.commit()

            return True

        except Exception as e:

            print("[db] rename failed:", e)

            conn.rollback()

            return False


def delete_person_db(pid):

    with _lock:

        conn = _conn()

        conn.execute(
            "DELETE FROM embeddings WHERE person_id=?",
            (pid,)
        )

        conn.execute(
            "DELETE FROM persons WHERE person_id=?",
            (pid,)
        )

        conn.commit()


def clear_all_db():

    with _lock:

        conn = _conn()

        conn.execute("DELETE FROM embeddings")
        conn.execute("DELETE FROM persons")

        conn.commit()


# -------------------------------------------------
# Migration from old numpy store
# -------------------------------------------------

def migrate_from_npy(

    embed_path="store/embeddings.npy",
    label_path="store/labels.json",
    meta_path="store/metadata.json"

):

    if not os.path.exists(embed_path):
        return 0

    raw = np.load(embed_path)

    with open(label_path) as f:
        labels = json.load(f)

    metadata = []

    if os.path.exists(meta_path):

        with open(meta_path) as f:
            metadata = json.load(f)

    if not metadata:

        metadata = [{"angle": "unknown"}] * len(labels)

    migrated = 0

    for emb, lbl, meta in zip(raw, labels, metadata):

        if not get_person(lbl):

            register_person(lbl)

        add_embedding(lbl, meta.get("angle", "unknown"), emb)

        migrated += 1

    print(f"[migration] imported {migrated} embeddings")

    return migrated