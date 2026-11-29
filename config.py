# -*- coding: utf-8 -*-
# Copyright (c) 2026 DramaPipeline Author. All rights reserved.
"""全局配置：读取环境变量与本地 .env，自动探测 FFmpeg，绝不硬编码任何密钥。"""
import os
import shutil
from pathlib import Path


def _load_dotenv(dotenv_path: Path) -> None:
    """使用标准库解析项目根目录 .env 文件（不覆盖已存在的非空环境变量）。"""
    if not dotenv_path.is_file():
        return
    for raw_line in dotenv_path.read_text(encoding="utf-8-sig", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip("'").strip('"')
        if k and not os.environ.get(k):
            os.environ[k] = v


def _win_user_env(var_name: str) -> str:
    """在 Windows 下只读回退查询当前用户级环境变量（兼容未重启终端的场景）。"""
    if os.name != "nt":
        return ""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Environment") as key:
            val, _ = winreg.QueryValueEx(key, var_name)
            return str(val).strip() if val else ""
    except Exception:
        return ""


def _resolve_llm_key() -> str:
    """按优先级获取 LLM API Key，过滤示例占位符。"""
    placeholders = {"", "sk-your-key", "sk-xxxx"}
    for candidate in (
        os.environ.get("LLM_KEY", ""),
        os.environ.get("DEEPSEEK_API_KEY", ""),
        _win_user_env("LLM_KEY"),
        _win_user_env("DEEPSEEK_API_KEY"),
    ):
        val = (candidate or "").strip()
        if val not in placeholders:
            return val
    return ""


def _resolve_binary(name: str, env_key: str, extra_candidates: list[str]) -> str:
    """解析外部多媒体命令行工具（ffmpeg / ffprobe）路径。"""
    env_val = (os.environ.get(env_key) or "").strip()
    if env_val and Path(env_val).is_file():
        return env_val
    found = shutil.which(name)
    if found:
        return found
    for cand in extra_candidates:
        if Path(cand).is_file():
            return cand
    return name


_FILE_ROOT = Path(__file__).resolve().parent
_load_dotenv(_FILE_ROOT / ".env")

ROOT = Path(os.environ.get("WORK_DIR") or _FILE_ROOT).resolve()
DATA = ROOT / "data"
DB_PATH = DATA / "pipeline.db"
WORKFLOWS_DIR = ROOT / "workflows"
PROMPTS_DIR = ROOT / "prompts"

LLM_BASE = os.environ.get("LLM_BASE", "https://api.deepseek.com/v1").strip()
LLM_KEY = _resolve_llm_key()
LLM_MODEL = os.environ.get("LLM_MODEL", "deepseek-chat").strip()

COMFY_URL = os.environ.get("COMFY_URL", "http://127.0.0.1:8188").strip()

def _discover_local_media_candidates(exe_name: str) -> list[str]:
    """在 Windows 常见盘符下自动探测便携版算力包自带的 ffmpeg / ffprobe，避免硬编码特定机器目录。"""
    if os.name != "nt":
        return []
    found: list[str] = []
    for drv in ("C", "D", "E", "F", "G"):
        root_d = Path(f"{drv}:/")
        if not root_d.exists():
            continue
        try:
            for d in root_d.glob("*"):
                if d.is_dir() and d.name.lower().startswith("comfyui"):
                    for sub in (d / "python" / exe_name, d / "python" / "Scripts" / exe_name):
                        if sub.is_file():
                            found.append(str(sub))
        except Exception:
            continue
    return found


FFMPEG_BIN = _resolve_binary(
    "ffmpeg",
    "FFMPEG_BIN",
    _discover_local_media_candidates("ffmpeg.exe"),
)
FFPROBE_BIN = _resolve_binary(
    "ffprobe",
    "FFPROBE_BIN",
    _discover_local_media_candidates("ffprobe.exe"),
)

DEFAULT_RESOLUTION = "1080P"
DEFAULT_VIDEO_ENGINE = "r2v_lms_1080p"
DEFAULT_ASPECT = "16:9"
SHOT_MIN_SEC, SHOT_MAX_SEC = 8, 15
HOOK_MIN_SEC = 4.0
MAX_ATTEMPTS = 3

# 支持的视频生成引擎档位：
# - r2v_standard:     MiniMax H3 Ref2VA + 8步加速 LoRA 标准精绘
# - r2v_fasth3:       FastH3 OmniRef 8步原生蒸馏极速草稿
# - r2v_lms_1080p:    MiniMax H3 Ref2VA 8步一采 + LMS 3D潜空间超分 + LMS r64 3步精修 (满血1080P二采)
# - r2v_fasth3_1080p: FastH3 8步 + RTX Video Super Resolution 1080P 直出
VIDEO_ENGINES = ("r2v_standard", "r2v_fasth3", "r2v_lms_1080p", "r2v_fasth3_1080p")

# 支持的图像生成底座档位：
# - t2i_turbo:        Qwen-Image 2.1 Turbo 6步极速版 (默认)
# - t2i_hq_realistic: Qwen-Image 2.1 全量底座 + Texture-Fix VAE 16步写实高精肌理版
IMAGE_ENGINES = ("t2i_turbo", "t2i_hq_realistic")

# 支持的字幕时间轴生成模式：
# - script_energy:  原著台词 + 240Hz~3400Hz 人声能量窗校准 (默认，零错别字)
# - asr_sensevoice: 本机 SenseVoiceSmall 音轨实录听写 + 能量窗切分 (适合即兴改词或无剧本素材)
SUBTITLE_MODES = ("script_energy", "asr_sensevoice")

# 视频提示词字符长度区间（验收要求 > 1500，新生成收敛目标 <= 5800，硬校验门限 7600 容纳编译层画风锁与连续性锚点）
PROMPT_MIN_LEN = 1550
PROMPT_TARGET_MAX_LEN = 5800
PROMPT_MAX_LEN = 7600

# Web 导演工作台监听配置（避开常用冲突端口 8000，默认 8600）
WEB_HOST = os.environ.get("WEB_HOST", "127.0.0.1").strip()
WEB_PORT = int(os.environ.get("WEB_PORT") or 8600)

DATA.mkdir(parents=True, exist_ok=True)


def get_video_canvas(resolution: str = DEFAULT_RESOLUTION, aspect: str = DEFAULT_ASPECT) -> tuple[int, int]:
    """根据分辨率档位与画幅比例（16:9 / 9:16 / 1:1）计算 32 像素对齐的模型基础采样宽高。"""
    res = (resolution or DEFAULT_RESOLUTION).upper()
    asp = (aspect or DEFAULT_ASPECT).strip()
    if "1080" in res:
        if asp == "1:1":
            return 768, 768
        w, h = (544, 960) if asp == "9:16" else (960, 544)
    elif "720" in res or "768" in res:
        if asp == "1:1":
            return 1024, 1024
        w, h = (768, 1344) if asp == "9:16" else (1344, 768)
    else:
        if asp == "1:1":
            return 640, 640
        w, h = (480, 864) if asp == "9:16" else (864, 480)
    return w, h


def get_vsr_target_canvas(aspect: str = DEFAULT_ASPECT) -> tuple[int, int]:
    """计算 RTX Video Super Resolution 1080P 超分目标宽高（8 像素对齐标准全高清）。"""
    asp = (aspect or DEFAULT_ASPECT).strip()
    if asp == "1:1":
        return 1080, 1080
    return (1080, 1920) if asp == "9:16" else (1920, 1080)


def get_asset_canvas(aspect: str = DEFAULT_ASPECT, category: str = "character") -> tuple[int, int]:
    """根据资产类别与项目画幅比例计算 32 像素对齐参考图画布：
    - 角色多视图设定板始终采用 16:9 横版高清画布 (1344x768) 容纳全身与特写；
    - 场景空镜在 9:16 竖屏剧下采用 768x1344 竖版构图，1:1 画幅下采用 1024x1024。
    """
    cat = (category or "character").strip().lower()
    asp = (aspect or DEFAULT_ASPECT).strip()
    if cat == "scene":
        if asp == "9:16":
            return 768, 1344
        if asp == "1:1":
            return 1024, 1024
    return 1344, 768


def mask_secret(secret: str) -> str:
    """脱敏回显 API 密钥（仅保留首尾少量字符，杜绝明文外泄）。"""
    s = (secret or "").strip()
    if not s:
        return ""
    if len(s) <= 8:
        return s[:2] + "****"
    return f"{s[:4]}****{s[-4:]}"


def reload_runtime_config() -> dict:
    """重新解析本地 .env 并热刷新运行时配置全局变量。"""
    global LLM_BASE, LLM_KEY, LLM_MODEL, COMFY_URL
    dotenv_path = ROOT / ".env"
    if dotenv_path.is_file():
        for raw_line in dotenv_path.read_text(encoding="utf-8-sig", errors="ignore").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip("'").strip('"')
            if k:
                os.environ[k] = v
    LLM_BASE = os.environ.get("LLM_BASE", "https://api.deepseek.com/v1").strip()
    LLM_KEY = _resolve_llm_key()
    LLM_MODEL = os.environ.get("LLM_MODEL", "deepseek-chat").strip()
    COMFY_URL = os.environ.get("COMFY_URL", "http://127.0.0.1:8188").strip()
    return {
        "llm_base": LLM_BASE,
        "llm_model": LLM_MODEL,
        "llm_key_masked": mask_secret(LLM_KEY),
        "has_llm_key": bool(LLM_KEY),
        "comfy_url": COMFY_URL,
    }


def save_env_settings(
    llm_base: str | None = None,
    llm_model: str | None = None,
    llm_key: str | None = None,
    comfy_url: str | None = None,
) -> dict:
    """安全更新项目根目录 .env 配置文件（空值或脱敏掩码不覆盖已有密钥）并热重载。"""
    dotenv_path = ROOT / ".env"
    existing_lines: list[str] = []
    kv_map: dict[str, str] = {}

    if dotenv_path.is_file():
        existing_lines = dotenv_path.read_text(encoding="utf-8-sig", errors="ignore").splitlines()
        for raw_line in existing_lines:
            s = raw_line.strip()
            if s and not s.startswith("#") and "=" in s:
                k, v = s.split("=", 1)
                kv_map[k.strip()] = v.strip().strip("'").strip('"')

    def _clean(val: str) -> str:
        return val.replace("\r", "").replace("\n", "").strip()

    updates: dict[str, str] = {}
    if llm_base is not None and _clean(llm_base):
        updates["LLM_BASE"] = _clean(llm_base)
    if llm_model is not None and _clean(llm_model):
        updates["LLM_MODEL"] = _clean(llm_model)
    if comfy_url is not None and _clean(comfy_url):
        updates["COMFY_URL"] = _clean(comfy_url)
    if llm_key is not None:
        cleaned_key = _clean(llm_key)
        if cleaned_key and "****" not in cleaned_key:
            updates["LLM_KEY"] = cleaned_key

    for k, v in updates.items():
        kv_map[k] = v
        os.environ[k] = v

    rebuilt: list[str] = []
    written_keys: set[str] = set()
    for raw_line in existing_lines:
        s = raw_line.strip()
        if s and not s.startswith("#") and "=" in s:
            k = s.split("=", 1)[0].strip()
            if k in kv_map:
                rebuilt.append(f"{k}={kv_map[k]}")
                written_keys.add(k)
                continue
        rebuilt.append(raw_line)

    for k, v in updates.items():
        if k not in written_keys:
            rebuilt.append(f"{k}={v}")
            written_keys.add(k)

    dotenv_path.write_text("\n".join(rebuilt).rstrip() + "\n", encoding="utf-8")
    return reload_runtime_config()
