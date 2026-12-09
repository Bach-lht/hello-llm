"""配置的唯一入口。

所有环境变量都在这里读取并校验。好处是：程序其他地方永远不会出现
os.getenv("XXX") —— 配置错了，只在一个地方报错，而且报的是人话。
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

# 读取项目根目录下的 .env（找不到就静默跳过，此时依赖系统环境变量）
load_dotenv()


class ConfigError(RuntimeError):
    """配置缺失或不合法。CLI 会捕获它并打印友好提示，而不是抛一堆堆栈。"""


@dataclass(frozen=True)
class Settings:
    api_key: str
    base_url: str
    model: str
    timeout: float
    max_retries: int


def load_settings() -> Settings:
    api_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
    if not api_key:
        raise ConfigError(
            "没读到 DEEPSEEK_API_KEY。\n"
            "  1) 确认项目根目录有 .env（可复制 .env.example）\n"
            "  2) 在里面填 DEEPSEEK_API_KEY=sk-..."
        )
    if not api_key.startswith("sk-"):
        raise ConfigError("DEEPSEEK_API_KEY 格式不对：应以 sk- 开头。")

    raw_timeout = os.getenv("REQUEST_TIMEOUT", "60").strip()
    try:
        timeout = float(raw_timeout)
    except ValueError as exc:
        raise ConfigError(f"REQUEST_TIMEOUT 必须是数字，当前是 {raw_timeout!r}") from exc
    if timeout <= 0:
        raise ConfigError("REQUEST_TIMEOUT 必须大于 0。")

    raw_retries = os.getenv("MAX_RETRIES", "2").strip()
    try:
        max_retries = int(raw_retries)
    except ValueError as exc:
        raise ConfigError(f"MAX_RETRIES 必须是整数，当前是 {raw_retries!r}") from exc

    return Settings(
        api_key=api_key,
        base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/"),
        model=os.getenv("DEFAULT_MODEL", "deepseek-chat").strip(),
        timeout=timeout,
        max_retries=max_retries,
    )
