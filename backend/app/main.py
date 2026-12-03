"""面试复仇者 · FastAPI 入口

- /api/*  提供预测、复盘、历史记录接口
- 其余路径 托管前端构建产物 frontend/dist（若存在）
"""
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from . import config, db, net
from .routers import adminkeys, predict, records, review

app = FastAPI(title="面试复仇者 API", version="0.1.0")


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    """把 FastAPI 默认的 422 英文报错转成友好的中文 400。"""
    fields = sorted({str(e.get("loc", ["?"])[-1]) for e in exc.errors()})
    return JSONResponse(
        status_code=400,
        content={"detail": f"请求参数不完整或无效：{', '.join(fields)}"},
    )

# 局域网手机访问需要放开跨域（本地项目，允许所有来源）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

db.init()

app.include_router(predict.router)
app.include_router(review.router)
app.include_router(records.router)
app.include_router(adminkeys.router)


@app.get("/api/health")
def health():
    return {
        "ok": True,
        "llm_ready": config.llm_ready(),
        "model": config.ZHIPU_MODEL,
        "asr_ready": bool(config.DASHSCOPE_API_KEY),
        "free_daily_limit": config.FREE_DAILY_LIMIT,
    }


@app.get("/api/usage")
def usage(request: Request):
    """当前调用方的 Key 模式与共享额度余量（供「设置」页展示）。"""
    if request.headers.get("x-user-key", "").strip():
        return {"mode": "own_key"}
    if config.llm_ready():
        used = db.usage_peek(net.client_ip(request))
        limit = config.FREE_DAILY_LIMIT
        return {
            "mode": "shared",
            "limit": limit,
            "used_today": used,
            "remaining": (limit - used) if limit > 0 else -1,
        }
    return {"mode": "mock"}


# 前端静态资源（必须在所有 API 路由之后挂载）
_dist = config.ROOT / "frontend" / "dist"
if (_dist / "index.html").exists():
    app.mount("/", StaticFiles(directory=str(_dist), html=True), name="static")
