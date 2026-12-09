# hello-llm

第一阶段（第 1–6 周）主项目：从第一次 API 调用，做到一个能给别人用的对话服务。

## 快速开始

```powershell
# 1. 首次初始化（只需一次）
uv sync

# 2. 配置密钥
copy .env.example .env
# 编辑 .env，填入 DEEPSEEK_API_KEY

# 3. 跑起来
uv run python -m hello_llm "你好"
```

## 两个 provider：云端与本地

同一套 `client.py`，换 `base_url` 就换服务商。默认走 DeepSeek，加 `--provider ollama` 切到本机模型。

```powershell
# 云端：约 0.5 秒，按 token 计费
uv run python -m hello_llm "用一句话介绍你自己" -v

# 本地：约 4 秒，免费、离线、不占额度
uv run python -m hello_llm "用一句话介绍你自己" --provider ollama -v

# 流式
uv run python -m hello_llm "数到五" --provider ollama --stream
```

### 本地模型为什么要单独建一个 `qwen3:8b-4k`

直接跑 `qwen3:8b` 会慢到不可用：Ollama 0.40 默认给它 **40960** 上下文，KV cache 撑到 11 GB，
8 GB 显存装不下，于是 46% 的层退回 CPU，生成速度掉到约 3 tok/s。

固定成 4096 之后：

| 模型 | 设备 | 生成速度 | 实测单轮延迟 |
|---|---|---|---|
| `qwen3:8b`（默认 40k 上下文） | 46% CPU / 54% GPU | ~3 tok/s | 93 s |
| `qwen3:8b-4k`（本文使用） | 100% GPU | ~60 tok/s | 4 s |

重建命令（换机器时照做）：

```powershell
@"
FROM qwen3:8b
PARAMETER num_ctx 4096
PARAMETER temperature 0.7
"@ | Set-Content -Encoding ASCII Modelfile
ollama create qwen3:8b-4k -f Modelfile
```

注意 qwen3 是思考型模型：它先把推理写进 `reasoning` 字段，再输出正文到 `content`。
`MAX_TOKENS` 太小（例如 200）会只看到推理、没有正文。本项目的 `client.py` 只取 `content`，
所以推理过程不会污染输出。

## 六周进度

- [x] W1 环境与第一次调用 —— 仓库能跑，README 有步骤
- [ ] W2 Python 工程化 —— 类型、校验、日志、重试、单测
- [ ] W3 FastAPI + 流式 —— 可 curl 调用的服务
- [ ] W4 数据与存储 —— 对话落库，可查历史
- [ ] W5 LLM 认知与对比 —— 三模型对比表 + 1500 字笔记
- [ ] W6 整合与 Gate 1 —— 浏览器界面，验收通过

## 目录

```
hello-llm/
├─ pyproject.toml     依赖（uv 管理）
├─ .env.example       环境变量模板（.env 不提交）
├─ hello_llm/
│  ├─ config.py       配置与校验：provider / 模型 / 超时 / token 预算
│  ├─ client.py       模型调用：超时、重试、流式、异常翻译
│  └─ cli.py          命令行入口
└─ tests/             单测（第 2 周开始写）
```

## 注意

- 不要把 `.env` 提交到 Git。
- 项目路径保持英文、无空格。
