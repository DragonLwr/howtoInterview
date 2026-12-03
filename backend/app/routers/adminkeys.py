"""服务器 Key 的查看/修改接口（站长权限）。"""
from typing import Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from .. import adminkeys

router = APIRouter(prefix="/api/admin")


class KeysIn(BaseModel):
    password: str = ""
    zhipu_api_key: Optional[str] = None
    zhipu_model: Optional[str] = None
    dashscope_api_key: Optional[str] = None
    asr_model: Optional[str] = None
    free_daily_limit: Optional[str] = None


@router.get("/keys")
def get_keys(request: Request):
    """查看服务器 Key 状态（打码预览）。仅本机可直接查；远程请用 POST 带密码。"""
    if not adminkeys.access_ok(request):
        raise HTTPException(
            403,
            "非本机访问：请在「⚙️ 设置」页输入 .env 中设置的管理员密码 ADMIN_PASSWORD 后保存，即可查看与修改",
        )
    return adminkeys.status()


@router.post("/keys")
def post_keys(request: Request, body: KeysIn):
    if not adminkeys.access_ok(request, body.password):
        raise HTTPException(
            403,
            "无权限：服务器 Key 只能在本机修改，或提供 .env 中设置的管理员密码 ADMIN_PASSWORD",
        )
    updates = {}
    if body.zhipu_api_key is not None:
        updates["ZHIPU_API_KEY"] = body.zhipu_api_key
    if body.zhipu_model is not None:
        updates["ZHIPU_MODEL"] = body.zhipu_model
    if body.dashscope_api_key is not None:
        updates["DASHSCOPE_API_KEY"] = body.dashscope_api_key
    if body.asr_model is not None:
        updates["ASR_MODEL"] = body.asr_model
    if body.free_daily_limit is not None:
        updates["FREE_DAILY_LIMIT"] = body.free_daily_limit
    adminkeys.apply_and_persist(updates)
    return {"ok": True, **adminkeys.status()}
