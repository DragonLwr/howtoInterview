"""全局配置：从项目根目录的 .env 读取各平台 API Key。"""
import os
from pathlib import Path

from dotenv import load_dotenv

# 项目根目录（面试复仇者/）
ROOT = Path(__file__).resolve().parent.parent.parent
# override=True：.env 的值优先于系统环境变量，
# 避免系统里残留的无效 DASHSCOPE_API_KEY / ZHIPU_API_KEY 干扰本项目。
# MIANSHI_ENV_FILE 可指定替代的 env 文件（测试用：强制演示模式，不烧真实额度）。
_ENV_FILE = os.getenv("MIANSHI_ENV_FILE") or str(ROOT / ".env")
ENV_FILE_PATH = _ENV_FILE  # 页面"服务器密钥"管理写入的文件（测试时可替换）
load_dotenv(_ENV_FILE, override=True)

# 管理员密码（可选）：公网部署后，非本机设备想在网页上改服务器 Key 时必须提供
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "").strip()

# ---- 智谱 BigModel（LLM 大脑，功能1/功能2 都用它） ----
ZHIPU_API_KEY = os.getenv("ZHIPU_API_KEY", "").strip()
ZHIPU_BASE_URL = os.getenv("ZHIPU_BASE_URL", "https://open.bigmodel.cn/api/paas/v4").strip()
ZHIPU_MODEL = os.getenv("ZHIPU_MODEL", "glm-4.7-flash").strip()

# ---- 阿里百炼 DashScope（语音转文字，功能2音频解析用） ----
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "").strip()
ASR_MODEL = os.getenv("ASR_MODEL", "").strip() or "qwen3-asr-flash"

# ---- 共享 Key 免费额度（混合模式）----
# 用户未自带 Key 时，用服务器共享 Key，每个 IP 每天最多调用几次；0 表示不限
try:
    FREE_DAILY_LIMIT = int(os.getenv("FREE_DAILY_LIMIT", "") or "10")
except ValueError:
    FREE_DAILY_LIMIT = 10

# ---- 本地数据 ----
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(exist_ok=True)
DB_PATH = DATA_DIR / "app.db"


def llm_ready() -> bool:
    """是否已配置 LLM Key；未配置时后端自动进入演示(mock)模式。"""
    return bool(ZHIPU_API_KEY)
