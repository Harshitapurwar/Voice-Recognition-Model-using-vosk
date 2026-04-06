from .db import get_connection

def create_table():
    conn = get_connection()
    cursor = conn.cursor()

    print("📦 Creating users table if not exists...")  # 👈 ADD THIS

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        dob TEXT,
        org TEXT,
        role TEXT,
        unique_id TEXT,
        embedding_list BLOB
    )
    """)

    conn.commit()
    conn.close()