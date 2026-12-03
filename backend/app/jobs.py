"""内存任务表：音频转写是长任务（30分钟音频约需2-5分钟处理），
前端提交后拿到 job_id 轮询进度。单进程 MVP 用内存字典足够。
"""
import threading
import time
import uuid

_jobs: dict = {}
_lock = threading.Lock()


def create() -> str:
    jid = uuid.uuid4().hex[:12]
    with _lock:
        _jobs[jid] = {
            "id": jid,
            "status": "queued",        # queued | transcribing | done | error
            "stage": "排队中",
            "progress": 0.0,
            "message": "",
            "transcript": None,
            "dialogue": None,        # [{speaker, text}] 按说话人整理的对话轮次
            "mode": None,            # live | mock
            "result": None,
            "record_id": None,
            "created": time.time(),
        }
    return jid


def update(jid: str, **kw) -> None:
    with _lock:
        if jid in _jobs:
            _jobs[jid].update(kw)


def get(jid: str):
    with _lock:
        j = _jobs.get(jid)
        return dict(j) if j else None
