"""LLM 客户端：走 OpenAI 兼容接口调智谱 GLM，要求模型输出 JSON 并做健壮解析。

混合 Key 模式：
- shared=True  用服务器 .env 里的共享 Key（带全局并发信号量，防止免费档限流）
- api_key=xxx  用用户自带的 Key（X-User-Key 请求头传入，服务器不落盘、不打日志）

换供应商只需改 .env 里的 ZHIPU_BASE_URL / ZHIPU_MODEL / ZHIPU_API_KEY，
任何 OpenAI 兼容平台（硅基流动、阿里百炼、DeepSeek……）都能直接替换。
"""
import json
import re
import threading
import time
from typing import Optional

from openai import AuthenticationError, OpenAI

from . import config


class InvalidUserKeyError(RuntimeError):
    """用户自带的 Key 无效（平台返回 401）。"""


_clients: dict = {}
_clients_lock = threading.Lock()
_shared_sem = threading.Semaphore(2)  # 共享 Key 全局并发上限（免费档限流保护）


def _client(api_key: str) -> OpenAI:
    k = (api_key, config.ZHIPU_BASE_URL)
    with _clients_lock:
        if k not in _clients:
            _clients[k] = OpenAI(
                api_key=api_key,
                base_url=config.ZHIPU_BASE_URL,
                timeout=300.0,
                max_retries=1,
            )
        return _clients[k]


def extract_json(text: str) -> dict:
    """从模型回复中抠出 JSON：兼容 ```json 代码块包裹、前后多余文字。"""
    t = (text or "").strip()
    m = re.search(r"```(?:json)?\s*(.*?)\s*```", t, re.S)
    if m:
        t = m.group(1)
    start, end = t.find("{"), t.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("模型未返回可解析的 JSON")
    return json.loads(t[start : end + 1])


def chat_json(
    system: str,
    user: str,
    *,
    api_key: Optional[str] = None,
    model: Optional[str] = None,
    shared: bool = False,
    temperature: float = 0.6,
    max_tokens: int = 12000,
) -> dict:
    """调用 LLM 并返回解析后的 dict。

    - api_key 非空：用用户自带 Key；Key 无效时抛 InvalidUserKeyError（不重试）。
    - shared=True：用服务器共享 Key，并受全局并发信号量约束。
    - 第一次带 temperature/max_tokens；若平台不支持这些参数，自动退化为默认参数重试。
    """
    key = (api_key or "").strip() or config.ZHIPU_API_KEY
    mdl = (model or "").strip() or config.ZHIPU_MODEL
    if not key:
        raise RuntimeError("没有可用的 API Key")

    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
    last_err: Optional[Exception] = None
    for kwargs in (
        {"temperature": temperature, "max_tokens": max_tokens},
        {},  # 兜底：只用默认参数，兼容性最好
    ):
        try:

            def _call():
                return _client(key).chat.completions.create(
                    model=mdl, messages=messages, **kwargs
                )

            if shared:
                with _shared_sem:
                    resp = _call()
            else:
                resp = _call()
            return extract_json(resp.choices[0].message.content or "")
        except AuthenticationError as e:
            # 401：Key 无效，重试没有意义
            if api_key:
                raise InvalidUserKeyError("API Key 无效或已过期") from e
            raise RuntimeError(f"服务器共享 Key 无效：{e}") from e
        except Exception as e:  # noqa: BLE001
            last_err = e
            time.sleep(2)
    raise RuntimeError(f"模型调用失败: {last_err}")
