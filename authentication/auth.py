import bcrypt
from database.db import connect,log
def register(username,password):
    username=username.strip()
    if len(username)<3 or len(username)>40: return False,"Username must be 3–40 characters."
    if len(password)<12: return False,"Use a password with at least 12 characters."
    try:
        with connect() as db: db.execute("INSERT INTO users(username,password_hash) VALUES(?,?)",(username,bcrypt.hashpw(password.encode(),bcrypt.gensalt()).decode()))
        return True,"Account created. You can now sign in."
    except Exception: return False,"That username is already in use."
def authenticate(username,password):
    with connect() as db:
        row=db.execute("SELECT * FROM users WHERE username=?",(username.strip(),)).fetchone()
        if row and bcrypt.checkpw(password.encode(),row["password_hash"].encode()):
            log(db,row["id"],None,"login"); return {"id":row["id"],"username":row["username"]}
        return None
