"""站长服务器 Key 管理：在网页上改 .env 并立即生效，无需重启、无需手动编辑文件。

安全模型：
- 仅本机（loopback，按 TCP 对端地址判断，不信 X-Forwarded-For 以免伪造）
  或提供正确 ADMIN_PASSWORD（.env 配置）的请求可查看/修改服务器 Key
- 修改会写回 config 加载的那个 env 文件（默认项目根 .env），同时更新运行时配置
"""
from pathlib import Path

from fastapi import Request

from . import config

LOOPBACK = {"127.0.0.1", "::1", "::ffff:127.0.0.1", "localhost"}

MANAGED = (
    "ZHIPU_API_KEY",
    "ZHIPU_MODEL",
    "ZHIPU_BASE_URL",
    "DASHSCOPE_API_KEY",
    "ASR_MODEL",
    "FREE_DAILY_LIMIT",
)


def peer_ip(request: Request) -> str:
    return request.client.host if request.client else ""


def access_ok(request: Request, password: str = "") -> bool:
    if peer_ip(request) in LOOPBACK:
        return True
    return bool(config.ADMIN_PASSWORD) and password == config.ADMIN_PASSWORD


def mask(value: str) -> str:
    if not value:
        return ""
    if len(value) <= 10:
        return value[:2] + "…"
    return f"{value[:5]}…{value[-4:]}（{len(value)} 位）"


def status() -> dict:
    return {
        "zhipu": {"set": bool(config.ZHIPU_API_KEY), "preview": mask(config.ZHIPU_API_KEY)},
        "dashscope": {"set": bool(config.DASHSCOPE_API_KEY), "preview": mask(config.DASHSCOPE_API_KEY)},
        "zhipu_model": config.ZHIPU_MODEL,
        "asr_model": config.ASR_MODEL,
        "free_daily_limit": config.FREE_DAILY_LIMIT,
        "admin_password_set": bool(config.ADMIN_PASSWORD),
    }


def apply_and_persist(updates: dict) -> None:
    """把 {ENV_NAME: value} 写入 env 文件（保留注释与其他行），并同步运行时配置。"""
    clean = {k: str(v).strip() for k, v in updates.items() if k in MANAGED and v is not None}
    if not clean:
        return
    path = Path(config.ENV_FILE_PATH)
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    remaining = dict(clean)
    out = []
    for line in lines:
        stripped = line.strip()
        hit = next((k for k in remaining if stripped.startswith(f"{k}=")), None)
        if hit:
            out.append(f"{hit}={remaining.pop(hit)}")
        else:
            out.append(line)
    out.extend(f"{k}={v}" for k, v in remaining.items())
    path.write_text("\n".join(out) + "\n", encoding="utf-8")

    # 运行时立即生效（各调用点都是按需读 config，无需重启）
    if "ZHIPU_API_KEY" in clean:
        config.ZHIPU_API_KEY = clean["ZHIPU_API_KEY"]
    if "ZHIPU_MODEL" in clean and clean["ZHIPU_MODEL"]:
        config.ZHIPU_MODEL = clean["ZHIPU_MODEL"]
    if "ZHIPU_BASE_URL" in clean and clean["ZHIPU_BASE_URL"]:
        config.ZHIPU_BASE_URL = clean["ZHIPU_BASE_URL"]
    if "DASHSCOPE_API_KEY" in clean:
        config.DASHSCOPE_API_KEY = clean["DASHSCOPE_API_KEY"]
    if "ASR_MODEL" in clean and clean["ASR_MODEL"]:
        config.ASR_MODEL = clean["ASR_MODEL"]
    if "FREE_DAILY_LIMIT" in clean:
        try:
            config.FREE_DAILY_LIMIT = int(clean["FREE_DAILY_LIMIT"] or 10)
        except ValueError:
            pass
