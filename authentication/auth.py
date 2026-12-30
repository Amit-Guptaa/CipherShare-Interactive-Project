import os

import bcrypt
from database.db import connect, log


def is_admin_user(username: str) -> bool:
    """Return whether this account matches the configured admin username."""
    configured = os.environ.get("CIPHERSHARE_ADMIN_USERNAME")
    if not configured:
        try:
            import streamlit as st

            configured = st.secrets.get("CIPHERSHARE_ADMIN_USERNAME")
        except Exception:
            configured = None
    return bool(configured and username.strip().casefold() == configured.strip().casefold())


def register(username,password):
    username=username.strip()
    if len(username)<3 or len(username)>40: return False,"Username must be 3–40 characters."
    if len(password)<12: return False,"Use a password with at least 12 characters."
    try:
        with connect() as db:
            cursor = db.execute(
                "INSERT INTO users(username,password_hash) VALUES(?,?)",
                (username, bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()),
            )
            log(db, cursor.lastrowid, None, "register")
        return True,"Account created. You can now sign in."
    except Exception: return False,"That username is already in use."
def authenticate(username,password):
    with connect() as db:
        row=db.execute("SELECT * FROM users WHERE username=?",(username.strip(),)).fetchone()
        if row and bcrypt.checkpw(password.encode(),row["password_hash"].encode()):
            log(db,row["id"],None,"login"); return {"id":row["id"],"username":row["username"]}
        return None
