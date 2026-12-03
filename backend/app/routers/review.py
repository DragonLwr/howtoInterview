"""功能2：面试结算 —— 文字总结 或 上传面试录音（自动转写）-> 薄弱点 + 补强计划 + B站资源。

音频流程：上传 -> PyAV 解码切块 -> 百炼 qwen3-asr-flash 逐块转写 -> LLM 复盘。
转写是长任务，POST /api/review/audio 立即返回 job_id，前端轮询 GET /api/review/audio/{job_id}。
隐私：任务结束后立即删除上传的音频与切片，只在数据库保留转写文本与报告。
"""
import re
import shutil
import threading
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from starlette.concurrency import run_in_threadpool

from .. import asr, config, db, jobs, llm, mock_data, net, prompts

router = APIRouter(prefix="/api")


def _llm_review(summary: str, jd: str, position: str, user_key: str, user_model: str) -> tuple:
    """按混合 Key 策略调用 LLM 复盘，返回 (result, mode)。同步函数，调用方放线程池。"""
    if user_key:
        return (
            llm.chat_json(
                prompts.REVIEW_SYSTEM,
                prompts.build_review_user(summary, jd, position),
                api_key=user_key,
                model=user_model,
            ),
            "live",
        )
    if config.llm_ready():
        return (
            llm.chat_json(
                prompts.REVIEW_SYSTEM,
                prompts.build_review_user(summary, jd, position),
                shared=True,
            ),
            "live",
        )
    return mock_data.review_result(), "mock"


@router.post("/review")
async def review(
    request: Request,
    summary: str = Form(""),
    jd: str = Form(""),
    position: str = Form(""),
):
    summary = summary.strip()
    if not summary:
        raise HTTPException(400, "请填写面试回忆总结")

    user_key = request.headers.get("x-user-key", "").strip()
    user_model = request.headers.get("x-user-model", "").strip()

    remaining: Optional[int] = None
    if not user_key and config.llm_ready():
        allowed, remaining = db.usage_consume(net.client_ip(request), config.FREE_DAILY_LIMIT)
        if not allowed:
            raise HTTPException(
                429,
                f"今日共享额度已用完（每个 IP 每天 {config.FREE_DAILY_LIMIT} 次）。"
                "你可以在「⚙️ 设置」页填入自己的免费智谱 Key（注册约 3 分钟），之后不限次数。",
            )

    try:
        result, mode = await run_in_threadpool(
            _llm_review, summary, jd.strip(), position.strip(), user_key, user_model
        )
    except llm.InvalidUserKeyError:
        raise HTTPException(401, "你填写的 API Key 无效或已过期，请到「⚙️ 设置」页检查")
    except Exception as e:  # noqa: BLE001
        raise HTTPException(502, f"模型调用失败：{e}")

    title = position.strip() or "面试复盘"
    rid = db.save_record(
        "review",
        title,
        mode,
        {"position": position},
        {"summary": summary[:5000], "jd": jd[:3000]},
        result,
    )
    return {"id": rid, "mode": mode, "remaining": remaining, "result": result}


# ---------------- 音频结算 ----------------

def _safe_name(filename: str) -> str:
    name = (filename or "audio").replace("\\", "/").split("/")[-1]
    name = re.sub(r"[^\w.\-]", "_", name)[:80]
    return name or "audio"


def _llm_dialog(transcript: str, user_key: str, user_model: str):
    """把连续转写稿重排为 [{speaker, text}] 对话轮次；失败返回 None（不阻塞主流程）。"""
    try:
        if user_key:
            d = llm.chat_json(
                prompts.DIALOG_SYSTEM,
                prompts.build_dialog_user(transcript),
                api_key=user_key,
                model=user_model,
            )
        else:
            d = llm.chat_json(
                prompts.DIALOG_SYSTEM,
                prompts.build_dialog_user(transcript),
                shared=True,
            )
    except Exception:  # noqa: BLE001
        return None
    turns = d.get("turns") if isinstance(d, dict) else None
    if not isinstance(turns, list):
        return None
    out = []
    for t in turns:
        if isinstance(t, dict) and str(t.get("text", "")).strip():
            sp = str(t.get("speaker", "其他")).strip()
            if sp not in ("面试官", "候选人", "其他"):
                sp = "其他"
            out.append({"speaker": sp, "text": str(t["text"]).strip()})
    return out or None


def _format_dialogue(dialogue) -> str:
    return "\n".join(f"{t['speaker']}：{t['text']}" for t in dialogue)


def _run_audio_job(jid, src, workdir, position, jd, language, user_key, user_model, ip):
    """后台线程：转写 -> 对话整理 -> LLM 复盘 -> 落库；无论成败最后删除音频文件。"""
    try:
        # 没有 LLM Key 时直接报错，绝不静默回退演示数据（转写已消耗真实百炼额度，假报告会误导用户）
        llm_available = bool(user_key) or config.llm_ready()
        if not llm_available:
            jobs.update(
                jid, status="error", stage="缺少 LLM Key",
                message="未配置智谱 ZHIPU_API_KEY：语音复盘需要 LLM 生成报告（转写只消耗百炼额度）。"
                        "请到 bigmodel.cn 免费创建 Key，填入项目 .env 后重启服务再试",
            )
            return
        # 共享 LLM 额度预扣（转写本身消耗站长的百炼额度，LLM 部分遵循混合 Key 策略）
        if not user_key:
            allowed, _rem = db.usage_consume(ip, config.FREE_DAILY_LIMIT)
            if not allowed:
                jobs.update(
                    jid, status="error", stage="额度不足",
                    message=f"今日共享额度已用完（每 IP 每天 {config.FREE_DAILY_LIMIT} 次），"
                            "请在「⚙️ 设置」页填入自己的智谱 Key",
                )
                return

        def _progress(done: int, total: int) -> None:
            jobs.update(jid, stage=f"转写中（第 {done}/{total} 段）", progress=0.05 + 0.75 * done / total)

        jobs.update(jid, status="transcribing", stage="解码并切分音频", progress=0.03)
        transcript, duration = asr.transcribe_file(src, workdir, language=language, progress=_progress)
        jobs.update(jid, stage="转写完成，按说话人整理对话", progress=0.8, transcript=transcript[:200000])

        # 对话重构：把连续转写稿整理成 面试官/候选人 轮次（失败则回退原文）
        dialogue = _llm_dialog(transcript, user_key, user_model)
        body = _format_dialogue(dialogue) if dialogue else transcript
        jobs.update(jid, stage="对话整理完成，AI 复盘中", progress=0.87)

        summary = (
            f"【面试录音自动转写稿，约 {max(1, int(duration // 60))} 分钟，可能存在同音字错误，请结合上下文理解。"
            + ("已按说话人整理为『面试官/候选人』对话格式。" if dialogue else "未区分说话人，为连续文本。")
            + "请据此复盘候选人的表现，qa_review 的题目必须来自下文面试官的真实提问】\n\n"
            + body
        )
        result, mode = _llm_review(summary, jd, position, user_key, user_model)
        title = (position or "面试复盘") + "（语音）"
        rid = db.save_record(
            "review",
            title,
            mode,
            {"position": position, "audio_name": src.name, "duration_sec": int(duration),
             "language": language, "dialogue": dialogue},
            {"summary": summary[:5000]},
            result,
        )
        jobs.update(jid, status="done", stage="完成", progress=1.0,
                    result=result, record_id=rid, dialogue=dialogue, mode=mode)
    except llm.InvalidUserKeyError:
        jobs.update(jid, status="error", stage="Key 无效",
                    message="你填写的 API Key 无效或已过期，请到「⚙️ 设置」页检查")
    except Exception as e:  # noqa: BLE001
        jobs.update(jid, status="error", stage="失败", message=str(e)[:500])
    finally:
        # 隐私：任务结束立即删除上传的音频与 WAV 切片
        shutil.rmtree(workdir, ignore_errors=True)


@router.post("/review/audio")
async def review_audio(
    request: Request,
    audio_file: UploadFile = File(...),
    position: str = Form(""),
    jd: str = Form(""),
    language: str = Form(""),
):
    if not config.DASHSCOPE_API_KEY:
        raise HTTPException(
            400,
            "语音转写未开通，需要四步：① 注册阿里云账号并实名认证，打开百炼控制台 bailian.console.aliyun.com；"
            "② 控制台 → API-KEY → 创建 Key（sk- 开头，只显示一次）；"
            "③ 在「模型广场」搜索 qwen3-asr-flash 点击「立即开通」（免费模型也要开通，否则报 AccessDenied.Unpurchased）；"
            "④ 把 Key 填入本页「⚙️ 设置 → 服务器密钥」（立即生效），或填入项目根目录 .env 的 DASHSCOPE_API_KEY= 后重启服务；"
            "sk-ws- 开头的业务空间 Key 需该空间也开通此模型。配置完成前可先使用文字总结模式。",
        )
    data = await audio_file.read()
    if not data:
        raise HTTPException(400, "上传的音频文件为空")
    if len(data) > asr.MAX_UPLOAD_BYTES:
        raise HTTPException(400, "音频文件过大（上限 500MB）")
    language = language.strip().lower()
    if language not in ("", "zh", "en"):
        language = ""

    jid = jobs.create()
    workdir = config.DATA_DIR / "uploads" / jid
    workdir.mkdir(parents=True, exist_ok=True)
    src = workdir / _safe_name(audio_file.filename or "audio")
    src.write_bytes(data)

    user_key = request.headers.get("x-user-key", "").strip()
    user_model = request.headers.get("x-user-model", "").strip()
    threading.Thread(
        target=_run_audio_job,
        args=(jid, src, workdir, position.strip(), jd.strip(), language,
              user_key, user_model, net.client_ip(request)),
        daemon=True,
    ).start()
    return {"job_id": jid}


@router.get("/review/audio/{jid}")
def review_audio_status(jid: str):
    j = jobs.get(jid)
    if not j:
        raise HTTPException(404, "任务不存在或已过期")
    return j
