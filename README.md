# hello-llm

第一阶段（第 1–6 周）主项目：从第一次 API 调用，做到一个能给别人用的对话服务。

## 快速开始

```powershell
# 1. 首次初始化（只需一次）
uv sync

# 2. 配置密钥
copy .env.example .env
# 编辑 .env，填入 DEEPSEEK_API_KEY

# 3. 跑起来（第 1 周结束时应该能做到）
uv run python -m hello_llm "你好"
```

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
├─ pyproject.toml     依赖与方言配置（uv 管理）
├─ .env.example       环境变量模板（.env 不提交）
├─ hello_llm/         源码（第 1 周由你亲手建起来）
│  ├─ config.py       配置读取与校验
│  ├─ client.py       模型调用封装：超时、重试、流式
│  ├─ logging_setup.py
│  └─ cli.py          命令行入口
└─ tests/             单测（第 2 周开始写）
```

## 注意

- 不要把 `.env` 提交到 Git。
- 项目路径保持英文、无空格。
