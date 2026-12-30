from database.db import connect
def recent_activity(user_id,limit=100):
    with connect() as db:
        rows=db.execute("SELECT action,status,details,created_at FROM activity WHERE user_id=? ORDER BY id DESC LIMIT ?",(user_id,limit)).fetchall()
        return [dict(row) for row in rows]
