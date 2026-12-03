"""历史记录：查询/删除已保存的预测与复盘。"""
from typing import Optional

from fastapi import APIRouter, HTTPException

from .. import db

router = APIRouter(prefix="/api")


@router.get("/records")
def get_records(kind: Optional[str] = None):
    return db.list_records(kind)


@router.get("/records/{rid}")
def get_record(rid: int):
    r = db.get_record(rid)
    if not r:
        raise HTTPException(404, "记录不存在")
    return r


@router.delete("/records/{rid}")
def delete_record(rid: int):
    if not db.delete_record(rid):
        raise HTTPException(404, "记录不存在")
    return {"ok": True}
