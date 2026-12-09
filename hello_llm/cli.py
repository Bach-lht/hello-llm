"""命令行入口：只做三件事——解析参数、调用、输出结果。

业务逻辑一律不放这里。这样以后加 Web 界面时，CLI 和 API 能共用同一个 client。
"""

from __future__ import annotations

import argparse
import sys
import time

from .client import LLMClient, LLMError
from .config import ConfigError, load_settings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hello-llm",
        description="第一阶段：和模型说第一句话。",
        epilog='示例：python -m hello_llm "什么是 RAG" --provider ollama --stream',
    )
    parser.add_argument("prompt", nargs="?", help="要问模型的话；省略则从标准输入读取")
    parser.add_argument(
        "--provider", choices=["deepseek", "ollama"],
        help="用哪家的模型，默认读环境变量 LLM_PROVIDER（缺省 deepseek）",
    )
    parser.add_argument("--model", help="覆盖默认模型，如 deepseek-flash / qwen3:8b-4k")
    parser.add_argument("--temperature", type=float, default=0.7, help="采样温度，默认 0.7")
    parser.add_argument("--max-tokens", type=int, help="回复的最大 token 数，默认读 MAX_TOKENS")
    parser.add_argument("--stream", action="store_true", help="逐字输出")
    parser.add_argument("-v", "--verbose", action="store_true", help="在 stderr 打印耗时与 token 用量")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    prompt = args.prompt if args.prompt is not None else sys.stdin.read().strip()
    if not prompt:
        print('用法：python -m hello_llm "你好"', file=sys.stderr)
        return 2

    try:
        settings = load_settings(args.provider)
    except ConfigError as exc:
        print(f"配置错误：{exc}", file=sys.stderr)
        return 1

    client = LLMClient(settings)
    started = time.perf_counter()

    try:
        if args.stream:
            for piece in client.stream(prompt, model=args.model,
                                       temperature=args.temperature,
                                       max_tokens=args.max_tokens):
                sys.stdout.write(piece)
                sys.stdout.flush()
            sys.stdout.write("\n")
        else:
            print(client.chat(prompt, model=args.model,
                              temperature=args.temperature,
                              max_tokens=args.max_tokens))
    except LLMError as exc:
        print(f"调用失败：{exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\n已中断。", file=sys.stderr)
        return 130

    if args.verbose:
        elapsed = time.perf_counter() - started
        model = args.model or settings.model
        extra = ""
        if client.last_usage is not None:
            in_tok, out_tok = client.last_usage
            extra = f" | {in_tok} in / {out_tok} out tokens"
        print(f"[provider={settings.provider} model={model} | {elapsed:.2f}s{extra}]",
              file=sys.stderr)

    return 0
