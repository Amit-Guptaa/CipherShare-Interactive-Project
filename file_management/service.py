import io
import os
import uuid
from pathlib import Path
from database.db import connect,log
from encryption.crypto import encrypt,decrypt
from classification.predict import predict
MAX_BYTES=20*1024*1024
STORE=Path(os.environ.get("CIPHERSHARE_STORAGE","storage/encrypted_files"))
def extract_text(name,data):
    ext=Path(name).suffix.lower()
    if ext==".txt": return data.decode("utf-8",errors="replace")
    if ext==".pdf":
        try:
            from pypdf import PdfReader
            return "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(data)).pages)
        except ImportError: raise ValueError("PDF support needs pypdf. Install requirements.txt.")
    if ext==".docx":
        try:
            from docx import Document
            return "\n".join(p.text for p in Document(io.BytesIO(data)).paragraphs)
        except ImportError: raise ValueError("DOCX support needs python-docx. Install requirements.txt.")
    raise ValueError("Only PDF, TXT, and DOCX files are supported.")
def upload_file(user_id,name,data,minimum="Public"):
    if len(data)>MAX_BYTES: raise ValueError("Files must be 20 MB or smaller.")
    suggested,confidence=predict(extract_text(name,data))
    order={"Public":0,"Internal":1,"Confidential":2}
    if minimum not in order: raise ValueError("Invalid sensitivity level.")
    category=max((suggested,minimum),key=order.get); fid=uuid.uuid4().hex
    nonce,wrapped,cipher=encrypt(data,fid.encode()); STORE.mkdir(parents=True,exist_ok=True)
    storage_name=fid+".bin"; (STORE/storage_name).write_bytes(cipher)
    try:
        with connect() as db:
            db.execute("INSERT INTO files(id,owner_id,filename,category,confidence,nonce,wrapped_dek,storage_name) VALUES(?,?,?,?,?,?,?,?)",(fid,user_id,Path(name).name,category,confidence,nonce,wrapped,storage_name))
            log(db,user_id,fid,"upload",details=category)
    except Exception:
        (STORE/storage_name).unlink(missing_ok=True); raise
    return {"id":fid,"category":category,"suggested":suggested,"confidence":confidence}
def list_files(user_id,owned_only=False):
    with connect() as db:
        if owned_only: rows=db.execute("SELECT * FROM files WHERE owner_id=? ORDER BY created_at DESC",(user_id,)).fetchall()
        else: rows=db.execute("SELECT f.*,CASE WHEN f.owner_id=? THEN 'owner' ELSE p.permission END permission FROM files f LEFT JOIN permissions p ON p.file_id=f.id AND p.user_id=? WHERE f.owner_id=? OR p.user_id=? ORDER BY f.created_at DESC",(user_id,user_id,user_id,user_id)).fetchall()
        result=[]
        for row in rows:
            item=dict(row)
            item["shares"]=[dict(x) for x in db.execute("SELECT p.user_id id,u.username,p.permission FROM permissions p JOIN users u ON u.id=p.user_id WHERE p.file_id=?",(row["id"],))] if row["owner_id"]==user_id else []
            result.append(item)
        return result
def share_file(owner_id,file_id,username,permission):
    if permission not in ("viewer","owner"): return False,"Invalid permission."
    with connect() as db:
        file_row=db.execute("SELECT owner_id FROM files WHERE id=?",(file_id,)).fetchone()
        target=db.execute("SELECT id FROM users WHERE username=?",(username.strip(),)).fetchone()
        if not file_row or file_row["owner_id"]!=owner_id:
            log(db,owner_id,file_id,"share","denied"); return False,"Only the file owner can share it."
        if not target: return False,"No registered user has that username."
        if target["id"]==owner_id: return False,"You already own this file."
        db.execute("INSERT INTO permissions(file_id,user_id,permission) VALUES(?,?,?) ON CONFLICT(file_id,user_id) DO UPDATE SET permission=excluded.permission",(file_id,target["id"],permission))
        log(db,owner_id,file_id,"share",details=f"{username} ({permission})")
        return True,"File shared."
def revoke_share(owner_id,file_id,target_id):
    with connect() as db:
        db.execute("DELETE FROM permissions WHERE file_id=? AND user_id=? AND EXISTS(SELECT 1 FROM files WHERE id=? AND owner_id=?)",(file_id,target_id,file_id,owner_id))
        log(db,owner_id,file_id,"revoke")
def download_file(user_id,file_id):
    with connect() as db:
        row=db.execute("SELECT f.* FROM files f LEFT JOIN permissions p ON p.file_id=f.id AND p.user_id=? WHERE f.id=? AND (f.owner_id=? OR p.user_id=?)",(user_id,file_id,user_id,user_id)).fetchone()
        if not row:
            log(db,user_id,file_id,"download","denied"); raise PermissionError("You do not have permission to download this file.")
        try: data=decrypt(row["nonce"],row["wrapped_dek"],(STORE/row["storage_name"]).read_bytes(),file_id.encode())
        except Exception:
            log(db,user_id,file_id,"download","integrity_failure"); raise ValueError("File authentication failed. It may have been changed or the key is unavailable.")
        log(db,user_id,file_id,"download"); return data
