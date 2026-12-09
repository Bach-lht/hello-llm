"""配置的唯一入口。

所有环境变量都在这里读取并校验。好处是：程序其他地方永远不会出现
os.getenv("XXX") —— 配置错了，只在一个地方报错，而且报的是人话。

支持两个 provider：
  deepseek  云端 API，快、便宜、需要密钥
  ollama    本机模型，免费、离线、慢一些
切换方式：环境变量 LLM_PROVIDER，或命令行 --provider
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

# 读取项目根目录下的 .env（找不到就静默跳过，此时依赖系统环境变量）
load_dotenv()

PROVIDER_DEFAULTS: dict[str, dict[str, object]] = {
    "deepseek": {
        "base_url": "https://api.deepseek.com",
        "model": "deepseek-chat",
        "timeout": 60.0,
    },
    "ollama": {
        "base_url": "http://127.0.0.1:11434/v1",
        "model": "qwen3:8b-4k",
        "timeout": 180.0,
    },
}


class ConfigError(RuntimeError):
    """配置缺失或不合法。CLI 会捕获它并打印友好提示，而不是抛一堆堆栈。"""


@dataclass(frozen=True)
class Settings:
    provider: str
    api_key: str
    base_url: str
    model: str
    timeout: float
    max_retries: int
    max_tokens: int


def _float_env(name: str, default: float) -> float:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        value = float(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} 必须是数字，当前是 {raw!r}") from exc
    if value <= 0:
        raise ConfigError(f"{name} 必须大于 0。")
    return value


def _int_env(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} 必须是整数，当前是 {raw!r}") from exc


def load_settings(provider: str | None = None) -> Settings:
    name = (provider or os.getenv("LLM_PROVIDER", "deepseek")).strip().lower()
    if name not in PROVIDER_DEFAULTS:
        raise ConfigError(
            f"未知的 provider：{name!r}，可选 {', '.join(PROVIDER_DEFAULTS)}"
        )
    defaults = PROVIDER_DEFAULTS[name]

    if name == "ollama":
        # 本地服务不校验密钥，但 OpenAI SDK 要求非空字符串
        api_key = (os.getenv("OLLAMA_API_KEY") or "ollama").strip()
        base_url = os.getenv("OLLAMA_BASE_URL", str(defaults["base_url"]))
        model = os.getenv("OLLAMA_MODEL", str(defaults["model"]))
        timeout_env = "OLLAMA_TIMEOUT"
    else:
        api_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
        if not api_key:
            raise ConfigError(
                "没读到 DEEPSEEK_API_KEY。\n"
                "  1) 确认项目根目录有 .env（可复制 .env.example）\n"
                "  2) 在里面填 DEEPSEEK_API_KEY=sk-...\n"
                "  3) 或者加 --provider ollama 跑本地模型"
            )
        if not api_key.startswith("sk-"):
            raise ConfigError("DEEPSEEK_API_KEY 格式不对：应以 sk- 开头。")
        base_url = os.getenv("DEEPSEEK_BASE_URL", str(defaults["base_url"]))
        model = os.getenv("DEFAULT_MODEL", str(defaults["model"]))
        timeout_env = "REQUEST_TIMEOUT"

    return Settings(
        provider=name,
        api_key=api_key,
        base_url=base_url.rstrip("/"),
        model=model.strip(),
        timeout=_float_env(timeout_env, float(defaults["timeout"])),
        max_retries=_int_env("MAX_RETRIES", 2),
        max_tokens=_int_env("MAX_TOKENS", 1024),
    )
