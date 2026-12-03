"""功能1：面试预测 —— JD + 简历 + 难度 -> 考察方向 & 高概率题目。

Key 策略（混合模式）：
1. 请求头带 X-User-Key -> 用用户自己的 Key，不限次
2. 否则若服务器配置了共享 Key -> 每 IP 每天限 FREE_DAILY_LIMIT 次
3. 都没有 -> 演示模式（mock 数据），不限次
"""
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from starlette.concurrency import run_in_threadpool

from .. import config, db, llm, mock_data, net, prompts, resume_parser

router = APIRouter(prefix="/api")


@router.post("/parse_resume")
async def parse_resume(resume_file: UploadFile = File(...)):
    """解析简历文件返回纯文本：供前端上传后即时预览，用户可手动修正后再提交预测。"""
    data = await resume_file.read()
    if len(data) > 10 * 1024 * 1024:
        raise HTTPException(400, "简历文件过大（上限 10MB）")
    try:
        text = resume_parser.extract_text(resume_file.filename or "", data)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"filename": resume_file.filename, "chars": len(text), "text": text[:30000]}


@router.post("/predict")
async def predict(
    request: Request,
    jd: str = Form(...),
    resume_text: str = Form(""),
    resume_file: Optional[UploadFile] = File(None),
    company: str = Form(""),
    position: str = Form(""),
    level: str = Form("mid"),
    stress: bool = Form(False),
):
    # 1) 简历：优先用上传文件解析出的文本
    if resume_file is not None and resume_file.filename:
        data = await resume_file.read()
        if len(data) > 10 * 1024 * 1024:
            raise HTTPException(400, "简历文件过大（上限 10MB）")
        try:
            parsed = resume_parser.extract_text(resume_file.filename, data)
            resume_text = (resume_text.strip() + "\n" + parsed).strip()
        except ValueError as e:
            raise HTTPException(400, str(e))

    jd = jd.strip()
    resume_text = (resume_text or "").strip()
    if not jd:
        raise HTTPException(400, "请填写招聘信息（JD）")
    if not resume_text:
        raise HTTPException(400, "请粘贴简历文本，或上传简历文件（PDF/Word/TXT）")
    if level not in prompts.LEVELS:
        raise HTTPException(400, "无效的难度等级")

    # 2) 调用模型（LLM 是同步阻塞调用，放进线程池避免卡死其他用户）
    user_key = request.headers.get("x-user-key", "").strip()
    user_model = request.headers.get("x-user-model", "").strip()
    system = prompts.PREDICT_SYSTEM
    user_prompt = prompts.build_predict_user(jd, resume_text, level, stress)

    remaining: Optional[int] = None
    if user_key:
        try:
            result = await run_in_threadpool(
                llm.chat_json, system, user_prompt, api_key=user_key, model=user_model
            )
            mode = "live"
        except llm.InvalidUserKeyError:
            raise HTTPException(401, "你填写的 API Key 无效或已过期，请到「⚙️ 设置」页检查")
        except Exception as e:  # noqa: BLE001
            raise HTTPException(502, f"模型调用失败：{e}")
    elif config.llm_ready():
        allowed, remaining = db.usage_consume(net.client_ip(request), config.FREE_DAILY_LIMIT)
        if not allowed:
            raise HTTPException(
                429,
                f"今日共享额度已用完（每个 IP 每天 {config.FREE_DAILY_LIMIT} 次）。"
                "你可以在「⚙️ 设置」页填入自己的免费智谱 Key（注册约 3 分钟），之后不限次数。",
            )
        try:
            result = await run_in_threadpool(llm.chat_json, system, user_prompt, shared=True)
            mode = "live"
        except Exception as e:  # noqa: BLE001
            raise HTTPException(502, f"模型调用失败：{e}。请检查服务器 .env 中的 ZHIPU_API_KEY。")
    else:
        result, mode = mock_data.predict_result(level, position), "mock"

    # 3) 落库
    title = " · ".join(x for x in [company.strip(), position.strip()] if x) or "面试预测"
    rid = db.save_record(
        "predict",
        title,
        mode,
        {"company": company, "position": position, "level": level, "stress": stress},
        {"jd": jd[:3000], "resume": resume_text[:5000]},
        result,
    )
    return {"id": rid, "mode": mode, "remaining": remaining, "result": result}
