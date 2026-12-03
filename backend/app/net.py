"""网络辅助函数。"""
from fastapi import Request


def client_ip(request: Request) -> str:
    """取客户端 IP：部署在反向代理（Nginx/Cloudflare）后时优先 X-Forwarded-For。"""
    xff = request.headers.get("x-forwarded-for")
    if xff:
        return xff.split(",")[0].strip()
    return request.client.host if request.client else "unknown"
