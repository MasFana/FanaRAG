import sqlite3
from database import init_db
from config import settings

def test_init_db():
    init_db()
    conn = sqlite3.connect(settings.db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='documents'")
    assert cursor.fetchone() is not None
    conn.close()