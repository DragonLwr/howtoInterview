# -*- coding: utf-8 -*-
"""后端 API 冒烟测试：用标准库构造 UTF-8 multipart 请求（与浏览器行为一致）。

用法：先启动后端，然后运行  .venv\\Scripts\\python scripts\\test_api.py
测试结束会清空 records 表（演示数据）。
"""
import io
import json
import math
import os
import struct
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
import wave as wave_mod

# Windows 控制台默认 GBK，强制 UTF-8 输出避免打印测试数据时崩溃
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = os.getenv("MIANSHI_TEST_BASE", "http://127.0.0.1:8000")

_failures = 0


def check(name: str, cond: bool, extra: str = "") -> None:
    global _failures
    print(("PASS " if cond else "FAIL ") + name + ("  " + extra if extra else ""))
    if not cond:
        _failures += 1


def build_multipart(fields: dict, files: dict | None = None) -> tuple[bytes, str]:
    boundary = uuid.uuid4().hex
    buf = io.BytesIO()
    for k, v in fields.items():
        buf.write(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n'.encode("utf-8"))
        buf.write(v.encode("utf-8") + b"\r\n")
    for k, (fname, content) in (files or {}).items():
        buf.write(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"; filename="{fname}"\r\n'
            f"Content-Type: application/octet-stream\r\n\r\n".encode("utf-8")
        )
        buf.write(content + b"\r\n")
    buf.write(f"--{boundary}--\r\n".encode("utf-8"))
    return buf.getvalue(), f"multipart/form-data; boundary={boundary}"


def post(path: str, fields: dict, files: dict | None = None, headers: dict | None = None):
    body, ct = build_multipart(fields, files)
    hdrs = {"Content-Type": ct}
    hdrs.update(headers or {})
    req = urllib.request.Request(BASE + path, data=body, headers=hdrs, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "ignore")
        try:
            return e.code, json.loads(raw)
        except json.JSONDecodeError:
            return e.code, raw


def post_json(path: str, payload: dict):
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "ignore")
        try:
            return e.code, json.loads(raw)
        except json.JSONDecodeError:
            return e.code, raw


def get(path: str):
    with urllib.request.urlopen(BASE + path, timeout=30) as r:
        return r.status, json.loads(r.read().decode("utf-8"))


def delete(path: str):
    req = urllib.request.Request(BASE + path, method="DELETE")
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.status


# 0) 预清理：删掉之前遗留的测试记录（含 curl GBK 乱码数据）
st, recs = get("/api/records")
for r in recs:
    delete(f"/api/records/{r['id']}")

# 1) health
st, res = get("/api/health")
check("health", st == 200 and res.get("ok") is True, json.dumps(res, ensure_ascii=False))

# 2) predict：UTF-8 中文表单 + 简历文件上传（resume_text 留空，全靠文件解析）
resume = "李明，2022年毕业于某大学计算机系，熟悉 Python 与 FastAPI，做过校园二手交易平台，日活约2000人。".encode("utf-8")
st, res = post(
    "/api/predict",
    {
        "jd": "招聘Python后端工程师：负责服务端核心模块开发，要求熟悉 FastAPI、MySQL、Redis",
        "resume_text": "",
        "level": "junior",
        "stress": "false",
        "company": "字节跳动",
        "position": "Python后端",
    },
    {"resume_file": ("简历.txt", resume)},
)
check("predict utf8+文件上传", st == 200 and res.get("mode") == "mock" and "result" in res, f"status={st}")

# 2.5) parse_resume 简历解析预览接口
st, res = post("/api/parse_resume", {}, {"resume_file": ("测试简历.txt", "李明，熟悉Python与FastAPI，做过校园二手交易平台".encode("utf-8"))})
check("简历解析预览", st == 200 and res.get("chars", 0) > 0 and "李明" in res.get("text", ""), f"status={st}")

# 2.6) parse_resume 拒绝不支持的格式
st, res = post("/api/parse_resume", {}, {"resume_file": ("简历.exe", b"binary")})
check("非法格式->400", st == 400, f"status={st}")

# 3) records 标题应为正确中文（验证 UTF-8 全链路无乱码）
st, recs = get("/api/records")
titles = [r.get("title") or "" for r in recs]
check("中文标题无乱码", any("字节跳动" in t for t in titles), str(titles))

# 4) 缺少 jd -> 友好 400
st, res = post("/api/predict", {"resume_text": "xx"}, None)
check("缺少jd->400", st == 400, f"status={st} detail={res.get('detail') if isinstance(res, dict) else res}")

# 5) 空 jd -> 友好 400（业务校验）
st, res = post("/api/predict", {"jd": "", "resume_text": "xx"}, None)
check("空jd->400", st == 400, f"status={st}")

# 6) 无简历 -> 友好 400
st, res = post("/api/predict", {"jd": "招聘前端", "resume_text": ""}, None)
check("无简历->400", st == 400, f"status={st}")

# 7) review 文本复盘
st, res = post("/api/review", {"summary": "面试官问了 GIL 和 asyncio，我答得很乱，项目QPS数据也没记住", "position": "Python后端"}, None)
check("review utf8", st == 200 and "result" in res, f"status={st}")

# 7.5) /api/usage 接口（混合模式状态查询）
st, res = get("/api/usage")
check("usage 接口", st == 200 and res.get("mode") in ("mock", "shared", "own_key"), json.dumps(res, ensure_ascii=False))

# 7.6) 用户自带无效 Key -> 401 友好提示（会真实请求智谱鉴权）
st, res = post("/api/predict", {"jd": "招聘Python后端", "resume_text": "测试简历"}, None, {"X-User-Key": "invalid-key-for-test"})
check("无效用户Key->401", st == 401, f"status={st} detail={res.get('detail') if isinstance(res, dict) else res}")

# 7.7) 单元测试：共享额度计数（直接调 db，不走 HTTP）
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from backend.app import config as app_config  # noqa: E402
from backend.app import db as app_db  # noqa: E402

app_db.init()
a1, r1 = app_db.usage_consume("test-ip-9.9.9.9", 2)
a2, r2 = app_db.usage_consume("test-ip-9.9.9.9", 2)
a3, r3 = app_db.usage_consume("test-ip-9.9.9.9", 2)
check("共享额度计数", a1 and r1 == 1 and a2 and r2 == 0 and not a3, f"{(a1, r1, a2, r2, a3, r3)}")
import sqlite3  # noqa: E402

_c = sqlite3.connect(app_config.DB_PATH)
_c.execute("DELETE FROM usage WHERE ip='test-ip-9.9.9.9'")
_c.commit()
_c.close()

# 7.8) 语音结算全链路：合成 3 秒正弦波 wav -> 真实调用百炼 ASR -> 任务轮询
#      纯正弦波没有人声，预期"转写结果为空"报错或幻觉文本走完流程，两者都证明链路已通
st, res = get("/api/health")
if not res.get("asr_ready"):
    check("语音结算链路（跳过：未配置 DASHSCOPE_API_KEY）", True)
else:
    tone = os.path.join(tempfile.gettempdir(), "mianshi_test_tone.wav")
    with wave_mod.open(tone, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(
            b"".join(
                struct.pack("<h", int(12000 * math.sin(2 * math.pi * 440 * i / 16000)))
                for i in range(16000 * 3)
            )
        )
    with open(tone, "rb") as f:
        st, res = post("/api/review/audio", {"position": "测试", "language": "zh"}, {"audio_file": ("tone.wav", f.read())})
    os.remove(tone)
    if st == 200 and isinstance(res, dict) and res.get("job_id"):
        jid = res["job_id"]
        final = None
        for _ in range(90):  # 最多等约 180 秒
            time.sleep(2)
            st2, j = get(f"/api/review/audio/{jid}")
            if st2 == 200 and j.get("status") in ("done", "error"):
                final = j
                break
        ok = final is not None and (
            final["status"] == "done" or "转写结果为空" in (final.get("message") or "")
        )
        info = {k: final.get(k) for k in ("status", "stage", "message")} if final else "轮询超时"
        check("语音结算链路（解码+百炼ASR+复盘）", ok, str(info))
    else:
        check("语音结算链路", False, f"status={st} res={str(res)[:200]}")

# 7.9) 服务器密钥页面管理（需 MIANSHI_TEST_ADMIN=1 显式开启，防止误改生产 .env）
if os.getenv("MIANSHI_TEST_ADMIN") == "1":
    st, res = post_json("/api/admin/keys", {"dashscope_api_key": "sk-test-only"})
    check("admin 设置Key", st == 200 and res.get("dashscope", {}).get("set") is True, f"status={st}")
    st2, h = get("/api/health")
    check("admin Key立即生效", st2 == 200 and h.get("asr_ready") is True)
    st3, res3 = post_json("/api/admin/keys", {"dashscope_api_key": ""})
    check("admin 清空Key", st3 == 200 and res3.get("dashscope", {}).get("set") is False)
    st4, h4 = get("/api/health")
    check("清空后恢复", st4 == 200 and h4.get("asr_ready") is False)
else:
    check("admin 密钥管理（跳过：未设 MIANSHI_TEST_ADMIN=1）", True)

# 8) 单条记录详情
st, recs = get("/api/records")
if recs:
    st2, detail = get(f"/api/records/{recs[0]['id']}")
    check("记录详情", st2 == 200 and isinstance(detail.get("result"), dict))

# 9) 清空测试数据
st, recs = get("/api/records")
for r in recs:
    delete(f"/api/records/{r['id']}")
st, recs = get("/api/records")
check("清空测试记录", st == 200 and len(recs) == 0, f"剩余={len(recs)}")

print("-" * 40)
print("ALL_OK" if _failures == 0 else f"{_failures} 项失败")
sys.exit(0 if _failures == 0 else 1)
