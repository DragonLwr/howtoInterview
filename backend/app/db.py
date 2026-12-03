"""SQLite 存储：预测/复盘记录都落在本地 data/app.db。"""
import json
import sqlite3
from datetime import datetime
from typing import Optional

from . import config


def _conn() -> sqlite3.Connection:
    c = sqlite3.connect(config.DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def init() -> None:
    with _conn() as c:
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS records (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                kind       TEXT NOT NULL,          -- predict | review
                created_at TEXT NOT NULL,
                title      TEXT,
                mode       TEXT,                   -- live | mock
                meta       TEXT,                   -- JSON: 公司/岗位/难度等
                input      TEXT,                   -- JSON: 输入摘要
                result     TEXT                    -- JSON: 模型输出
            )
            """
        )
        # 共享 Key 的每 IP 每日用量计数
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS usage (
                day   TEXT NOT NULL,
                ip    TEXT NOT NULL,
                count INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (day, ip)
            )
            """
        )


def save_record(kind: str, title: str, mode: str, meta: dict, input_data: dict, result: dict) -> int:
    with _conn() as c:
        cur = c.execute(
            "INSERT INTO records(kind, created_at, title, mode, meta, input, result) VALUES(?,?,?,?,?,?,?)",
            (
                kind,
                datetime.now().isoformat(timespec="seconds"),
                title,
                mode,
                json.dumps(meta, ensure_ascii=False),
                json.dumps(input_data, ensure_ascii=False),
                json.dumps(result, ensure_ascii=False),
            ),
        )
        return int(cur.lastrowid or 0)


def list_records(kind: Optional[str] = None, limit: int = 100) -> list:
    sql = "SELECT id, kind, created_at, title, mode FROM records"
    args: list = []
    if kind:
        sql += " WHERE kind=?"
        args.append(kind)
    sql += " ORDER BY id DESC LIMIT ?"
    args.append(limit)
    with _conn() as c:
        return [dict(r) for r in c.execute(sql, args).fetchall()]


def get_record(rid: int) -> Optional[dict]:
    with _conn() as c:
        r = c.execute("SELECT * FROM records WHERE id=?", (rid,)).fetchone()
    if not r:
        return None
    d = dict(r)
    for k in ("meta", "input", "result"):
        try:
            d[k] = json.loads(d.get(k) or "{}")
        except json.JSONDecodeError:
            d[k] = {}
    return d


def delete_record(rid: int) -> bool:
    with _conn() as c:
        cur = c.execute("DELETE FROM records WHERE id=?", (rid,))
        return cur.rowcount > 0


# ---------- 共享 Key 用量（按 IP 按天计数） ----------

def _today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def usage_peek(ip: str) -> int:
    """该 IP 今天已用掉的共享额度次数（不消耗）。"""
    with _conn() as c:
        row = c.execute("SELECT count FROM usage WHERE day=? AND ip=?", (_today(), ip)).fetchone()
    return int(row["count"]) if row else 0


def usage_consume(ip: str, limit: int) -> tuple:
    """消耗一次共享额度。

    返回 (allowed, remaining)；limit<=0 表示不限，remaining 恒为 -1。
    """
    if limit <= 0:
        return True, -1
    day = _today()
    with _conn() as c:
        row = c.execute("SELECT count FROM usage WHERE day=? AND ip=?", (day, ip)).fetchone()
        used = int(row["count"]) if row else 0
        if used >= limit:
            return False, 0
        c.execute(
            "INSERT INTO usage(day, ip, count) VALUES(?,?,1) "
            "ON CONFLICT(day, ip) DO UPDATE SET count = count + 1",
            (day, ip),
        )
        return True, limit - used - 1
