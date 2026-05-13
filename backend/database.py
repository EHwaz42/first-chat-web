import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "filechat.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            original_name TEXT NOT NULL,
            file_path TEXT NOT NULL,
            file_size INTEGER NOT NULL,
            mime_type TEXT DEFAULT 'text/plain',
            uploaded_by INTEGER REFERENCES users(id),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS api_config (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            provider TEXT NOT NULL DEFAULT 'openai',
            api_key TEXT DEFAULT '',
            api_base_url TEXT DEFAULT 'https://api.openai.com/v1',
            model_name TEXT NOT NULL DEFAULT 'gpt-3.5-turbo',
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER REFERENCES users(id),
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    # Default admin account
    from auth import hash_password
    cursor = conn.execute("SELECT id FROM users WHERE username = 'admin'")
    if not cursor.fetchone():
        conn.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
            ("admin", hash_password("admin123"), "admin"),
        )
    # Default API config
    cursor = conn.execute("SELECT id FROM api_config")
    if not cursor.fetchone():
        conn.execute(
            "INSERT INTO api_config (provider, api_key, api_base_url, model_name) VALUES (?, ?, ?, ?)",
            ("openai", "", "https://api.openai.com/v1", "gpt-3.5-turbo"),
        )
    conn.commit()
    conn.close()
