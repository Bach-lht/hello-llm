"""与模型通信的唯一出口。

为什么单独一层？因为以后要换模型、加缓存、记日志、加流式，都只改这个文件，
CLI 和 Web 层完全不用动。这一层还负责把 SDK 的异常翻译成人话。
"""

from __future__ import annotations

from collections.abc import Iterator

import openai
from openai import OpenAI

from .config import Settings


class LLMError(RuntimeError):
    """调用失败时抛出，消息本身就能直接展示给用户。"""


class LLMClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        # OpenAI 兼容协议：换 base_url 就等于换服务商
        self._client = OpenAI(
            api_key=settings.api_key,
            base_url=settings.base_url,
            timeout=settings.timeout,
            max_retries=settings.max_retries,  # 429 / 超时由 SDK 自动重试
        )
        # 最近一次非流式调用的 token 用量，供 CLI 的 -v 输出使用
        self.last_usage: tuple[int, int] | None = None

    # ---------------------------------------------------------------- 内部
    def _request(self, prompt: str, model: str | None, temperature: float,
                 stream: bool, max_tokens: int | None = None):
        return self._client.chat.completions.create(
            model=model or self.settings.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens or self.settings.max_tokens,
            stream=stream,
        )

    def _translate(self, exc: Exception) -> LLMError:
        """把 SDK 异常翻译成一句能照着做的话。"""
        if isinstance(exc, openai.AuthenticationError):
            return LLMError("密钥无效或已过期（401）。检查 .env 里的 DEEPSEEK_API_KEY。")
        if isinstance(exc, openai.RateLimitError):
            return LLMError("触发限流（429）。等几秒再试，或降低请求频率。")
        if isinstance(exc, openai.APITimeoutError):
            return LLMError(
                f"请求超时（超过 {self.settings.timeout:.0f} 秒）。检查网络，或调大 REQUEST_TIMEOUT。"
            )
        if isinstance(exc, openai.APIConnectionError):
            return LLMError("连不上接口。检查网络或代理设置。")
        if isinstance(exc, openai.APIStatusError):
            return LLMError(f"接口返回 {exc.status_code}：{exc.message}")
        return LLMError(f"调用失败：{exc}")

    # ---------------------------------------------------------------- 对外
    def chat(self, prompt: str, *, model: str | None = None,
             temperature: float = 0.7, max_tokens: int | None = None) -> str:
        """一次性拿到完整回复。"""
        try:
            resp = self._request(prompt, model, temperature, stream=False,
                                 max_tokens=max_tokens)
        except Exception as exc:  # noqa: BLE001 - 统一翻译后再抛
            raise self._translate(exc) from exc

        if resp.usage is not None:
            self.last_usage = (resp.usage.prompt_tokens, resp.usage.completion_tokens)
        return resp.choices[0].message.content or ""

    def stream(self, prompt: str, *, model: str | None = None,
               temperature: float = 0.7, max_tokens: int | None = None) -> Iterator[str]:
        """逐块吐出回复，用来做打字机效果。"""
        try:
            events = self._request(prompt, model, temperature, stream=True,
                                   max_tokens=max_tokens)
            for chunk in events:
                if not chunk.choices:  # 最后一个 usage 块可能没有 choices
                    continue
                delta = chunk.choices[0].delta.content
                if delta:
                    yield delta
        except LLMError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise self._translate(exc) from exc
