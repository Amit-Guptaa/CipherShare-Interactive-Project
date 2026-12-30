from database.db import connect


def admin_summary() -> dict[str, int]:
    with connect() as db:
        row = db.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM users) AS account_count,
                (SELECT COUNT(*) FROM activity
                 WHERE action = 'login' AND status = 'success') AS sign_in_count,
                (SELECT COUNT(DISTINCT user_id) FROM activity
                 WHERE action = 'login' AND status = 'success'
                   AND created_at >= datetime('now', '-7 days')) AS active_accounts_7d
            """
        ).fetchone()
        return dict(row)


def account_report(limit: int = 1000) -> list[dict]:
    with connect() as db:
        rows = db.execute(
            """
            SELECT
                u.username,
                u.created_at AS signed_up_at,
                SUM(CASE
                    WHEN a.action = 'login' AND a.status = 'success' THEN 1
                    ELSE 0
                END) AS sign_in_count,
                MAX(CASE
                    WHEN a.action = 'login' AND a.status = 'success'
                    THEN a.created_at
                END) AS last_sign_in
            FROM users AS u
            LEFT JOIN activity AS a ON a.user_id = u.id
            GROUP BY u.id, u.username, u.created_at
            ORDER BY u.created_at DESC, u.username COLLATE NOCASE
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]


def recent_sign_ins(limit: int = 200) -> list[dict]:
    with connect() as db:
        rows = db.execute(
            """
            SELECT u.username, a.created_at AS signed_in_at
            FROM activity AS a
            JOIN users AS u ON u.id = a.user_id
            WHERE a.action = 'login' AND a.status = 'success'
            ORDER BY a.id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]
