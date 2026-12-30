import os
import sqlite3
DB_PATH=os.environ.get("CIPHERSHARE_DB","data/ciphershare.sqlite3")
def connect():
    os.makedirs(os.path.dirname(DB_PATH) or ".",exist_ok=True)
    db=sqlite3.connect(DB_PATH,timeout=20); db.row_factory=sqlite3.Row; db.execute("PRAGMA foreign_keys=ON"); return db
def init_db():
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,username TEXT UNIQUE COLLATE NOCASE NOT NULL,password_hash TEXT NOT NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS files(id TEXT PRIMARY KEY,owner_id INTEGER NOT NULL REFERENCES users(id),filename TEXT NOT NULL,category TEXT NOT NULL,confidence REAL NOT NULL,nonce BLOB NOT NULL,wrapped_dek BLOB NOT NULL,storage_name TEXT NOT NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS permissions(file_id TEXT NOT NULL REFERENCES files(id) ON DELETE CASCADE,user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,permission TEXT NOT NULL CHECK(permission IN ('viewer','owner')),created_at TEXT DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(file_id,user_id));
        CREATE TABLE IF NOT EXISTS activity(id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users(id),file_id TEXT,action TEXT NOT NULL,status TEXT NOT NULL,details TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE INDEX IF NOT EXISTS idx_activity_user ON activity(user_id,created_at);
        """)
def log(db,user_id,file_id,action,status="success",details=""):
    db.execute("INSERT INTO activity(user_id,file_id,action,status,details) VALUES(?,?,?,?,?)",(user_id,file_id,action,status,details))
