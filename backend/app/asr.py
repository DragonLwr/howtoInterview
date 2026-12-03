"""语音转写（功能2 · 音频结算）

技术路线（支持 30 分钟~3 小时长音频，无需 OSS / 公网 URL / 系统 ffmpeg）：
1. PyAV 解码任意常见格式音频 -> 16kHz 单声道 PCM（PyAV 自带 FFmpeg 库）
2. 按 4 分钟切成 WAV 块（约 7.7MB/块，低于百炼 10MB 单文件限制）
3. 逐块调用百炼 qwen3-asr-flash（dashscope SDK 对 file:// 本地路径自动上传）
4. 拼接各块文本，交给 LLM 复盘
"""
import wave
from pathlib import Path
from typing import Callable, Optional

import av
from dashscope import MultiModalConversation

from . import config

CHUNK_SECONDS = 240              # 4 分钟/块：16kHz * 16bit * mono ≈ 7.68MB < 10MB
SAMPLE_RATE = 16000
BYTES_PER_SEC = SAMPLE_RATE * 2  # s16 单声道
MAX_DURATION_SEC = 3 * 3600      # 音频上限 3 小时
MAX_UPLOAD_BYTES = 500 * 1024 * 1024  # 上传文件上限 500MB


class AsrError(RuntimeError):
    """转写流程的业务异常，消息可直接展示给用户。"""


def probe_duration(path: Path) -> float:
    """读取音频时长（秒）。"""
    try:
        with av.open(str(path)) as container:
            if container.duration:
                return container.duration / 1_000_000
            stream = container.streams.audio[0]
            if stream.duration is not None and stream.time_base is not None:
                return float(stream.duration * stream.time_base)
    except AsrError:
        raise
    except Exception as e:  # noqa: BLE001
        raise AsrError(f"无法解码该音频文件（{e}）。请确认文件未损坏，或换成 mp3/m4a/wav 等常见格式")
    raise AsrError("无法读取音频时长")


def _decode_pcm16(path: Path):
    """生成器：解码为 16kHz 单声道 s16 PCM bytes。"""
    with av.open(str(path)) as container:
        stream = container.streams.audio[0]
        resampler = av.AudioResampler(format="s16", layout="mono", rate=SAMPLE_RATE)
        for frame in container.decode(stream):
            for rf in resampler.resample(frame):
                yield rf.to_ndarray().tobytes()
        try:  # flush 重采样器缓存（不同 PyAV 版本行为略有差异，失败可忽略）
            for rf in resampler.resample(None):
                yield rf.to_ndarray().tobytes()
        except Exception:  # noqa: BLE001
            pass


def split_to_wav_chunks(src: Path, work_dir: Path) -> list:
    """解码并切分为多个 4 分钟 WAV 块，返回文件路径列表。"""
    chunk_bytes = CHUNK_SECONDS * BYTES_PER_SEC
    chunks: list = []
    buf = bytearray()

    def _write(data: bytes) -> None:
        p = work_dir / f"chunk_{len(chunks):04d}.wav"
        with wave.open(str(p), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SAMPLE_RATE)
            w.writeframes(data)
        chunks.append(p)

    for data in _decode_pcm16(src):
        buf.extend(data)
        while len(buf) >= chunk_bytes:
            _write(bytes(buf[:chunk_bytes]))
            del buf[:chunk_bytes]
    if buf:
        _write(bytes(buf))
    if not chunks:
        raise AsrError("音频中没有解码到声音数据")
    return chunks


def _asr_chunk(path: Path, language: str) -> str:
    """调用百炼 qwen3-asr-flash 识别单个音频块。"""
    # 百炼 Windows Python SDK 本地文件格式：file://D:/xxx/yyy.wav
    uri = "file://" + str(path.resolve()).replace("\\", "/")
    asr_options = {"enable_itn": True}
    if language:
        asr_options["language"] = language
    invalid_key_hint = (
        "DASHSCOPE_API_KEY 无效或已过期：请到百炼控制台 bailian.console.aliyun.com 创建 API-KEY，"
        "填入项目根目录 .env 后重启服务（.env 的值优先于系统环境变量）"
    )
    unpurchased_hint = (
        f"你的百炼账号尚未开通模型 {config.ASR_MODEL}：免费模型也需要先开通——请到百炼控制台 → 模型广场 → "
        f"搜索 {config.ASR_MODEL} → 点击「立即开通」（免费）。若你的 Key 是 sk-ws- 开头的业务空间 Key，"
        "请确认该业务空间也已开通此模型，或改用默认业务空间的 Key"
    )
    try:
        resp = MultiModalConversation.call(
            model=config.ASR_MODEL,
            messages=[{"role": "user", "content": [{"audio": uri}]}],
            api_key=config.DASHSCOPE_API_KEY,
            asr_options=asr_options,
        )
    except Exception as e:  # noqa: BLE001
        msg = str(e)
        if "InvalidApiKey" in msg or "Invalid API-key" in msg:
            raise AsrError(invalid_key_hint)
        if "Unpurchased" in msg or "AccessDenied" in msg:
            raise AsrError(unpurchased_hint)
        raise AsrError(f"调用百炼语音识别异常：{e}")
    if getattr(resp, "status_code", 200) != 200:
        code = str(getattr(resp, "code", ""))
        if "InvalidApiKey" in code:
            raise AsrError(invalid_key_hint)
        if "Unpurchased" in code or "AccessDenied" in code:
            raise AsrError(unpurchased_hint)
        raise AsrError(
            f"百炼语音识别失败（{code} {getattr(resp, 'message', '')}）。"
            "请检查 DASHSCOPE_API_KEY 是否有效、免费额度是否用尽"
        )
    try:
        content = resp.output.choices[0].message.content
        if isinstance(content, list):
            return "".join(it.get("text", "") for it in content if isinstance(it, dict)).strip()
        return str(content or "").strip()
    except Exception as e:  # noqa: BLE001
        raise AsrError(f"解析语音识别结果失败：{e}")


def transcribe_file(
    src: Path,
    work_dir: Path,
    language: str = "",
    progress: Optional[Callable[[int, int], None]] = None,
) -> tuple:
    """转写整个音频文件，返回 (转写全文, 时长秒)。progress(已完成块数, 总块数)。"""
    if not config.DASHSCOPE_API_KEY:
        raise AsrError(
            "语音转写未开通：请在百炼控制台 bailian.console.aliyun.com 创建 API-KEY（sk- 开头），"
            "在「模型广场」开通 qwen3-asr-flash（免费），再填入项目 .env 的 DASHSCOPE_API_KEY= 并重启服务"
        )
    duration = probe_duration(src)
    if duration > MAX_DURATION_SEC:
        raise AsrError(f"音频时长约 {duration / 3600:.1f} 小时，超过 {MAX_DURATION_SEC // 3600} 小时上限")
    if duration < 1:
        raise AsrError("音频太短（不足 1 秒）")

    chunks = split_to_wav_chunks(src, work_dir)
    texts = []
    for i, c in enumerate(chunks):
        t = _asr_chunk(c, language)
        if t:
            texts.append(t)
        if progress:
            progress(i + 1, len(chunks))

    full = "\n".join(texts).strip()
    if not full:
        raise AsrError("转写结果为空：音频里可能没有人声，或音量过低")
    return full, duration
