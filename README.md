<p align="center">
  <h1 align="center">🎬 AI 动漫短剧自动化生成系统</h1>
  <p align="center"><b>Aidongman</b> — 基于双 Agent 协作的 AI 视频制作引擎</p>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?logo=python" alt="Python">
  <img src="https://img.shields.io/badge/LangGraph-1.0+-green" alt="LangGraph">
  <img src="https://img.shields.io/badge/DeepSeek-v4-5364ff" alt="DeepSeek">
  <img src="https://img.shields.io/badge/Seedance-1.5-ff6b35" alt="Seedance">
  <img src="https://img.shields.io/badge/Seedream-4.5-6c5ce7" alt="Seedream">
  <img src="https://img.shields.io/badge/CosyVoice-v3-00bcd4" alt="CosyVoice">
  <img src="https://img.shields.io/badge/license-MIT-brightgreen" alt="License">
</p>

---

## 📖 简介

输入一段文字剧本，系统自动完成：

```
剧本 → 角色/场景提取 → 角色卡+场景图生成 → 分镜规划 → 逐帧视频生成 → 字幕合成 → 成品短片
```

整个过程由 **两个 AI Agent 协作**完成，无需人工干预。

---

## 🏗️ 架构

```
                          ┌─────────────────────┐
                          │     剧本 (Text)      │
                          └──────────┬──────────┘
                                     │
                    ┌────────────────▼────────────────┐
                    │        DirectorAgent            │
                    │  ┌───────────────────────────┐  │
                    │  │ parse_script (DeepSeek)   │  │
                    │  │  → 角色(外貌+性格+音色)    │  │
                    │  │  → 场景(视觉元素+描述)     │  │
                    │  │  → 分镜(六要素+尾帧标记)   │  │
                    │  ├───────────────────────────┤  │
                    │  │ gen_char_cards (Seedream) │  │
                    │  │ gen_scene_images          │  │
                    │  ├───────────────────────────┤  │
                    │  │ human_review              │  │
                    │  └───────────────────────────┘  │
                    └────────────────┬────────────────┘
                                     │
                    ┌────────────────▼────────────────┐
                    │        VideoGenAgent            │
                    │  ┌───────────────────────────┐  │
                    │  │  for each shot:            │  │
                    │  │    LLM 动态选参考图         │  │
                    │  │    → Seedance 生成视频      │  │
                    │  │    → 提取尾帧传给下一帧      │  │
                    │  │    → CosyVoice TTS 配音     │  │
                    │  ├───────────────────────────┤  │
                    │  │ compose_final (FFmpeg)     │  │
                    │  │  → 拼接 + 字幕烧录 + 合成   │  │
                    │  └───────────────────────────┘  │
                    └────────────────┬────────────────┘
                                     │
                          ┌──────────▼──────────┐
                          │   成品动漫短片 (.mp4)  │
                          └─────────────────────┘
```

### LangGraph 工作流

```
START → parse_script → gen_char_cards → gen_scene_images → human_review
                                                                    │
                                                          ┌─ approved ─┐
                                                          │            │
                                                          ▼            │
                                                    video_render ◄────┘
                                                          │
                                                    ┌─ continue (循环)
                                                    │
                                                    ▼ done
                                               compose_final → END
```

---

## 🛠️ 技术栈

| 层级 | 技术 | 说明 |
|------|------|------|
| **语言** | Python 3.11+ | 异步 IO |
| **Agent 框架** | LangGraph | 状态机编排、条件路由、检查点 |
| **LLM** | DeepSeek v4-flash | 剧本分析、分镜 Prompt、参考图选择 |
| **文生图** | 火山方舟 Seedream 4.5 | 角色三视图、场景图 |
| **图生视频** | 火山方舟 Seedance 1.5 | 分镜视频，支持首帧参考 |
| **TTS** | 阿里云 CosyVoice v3 | 角色配音 |
| **后处理** | FFmpeg | 拼接、字幕烧录、尾帧提取 |
| **持久化** | MySQL + aiomysql | 项目、角色、分镜状态 |
| **配置** | Pydantic Settings + YAML | 环境变量注入 |
| **CLI** | Typer + Rich | 命令行交互、进度条 |
| **Web** | FastAPI + Uvicorn | REST API、管理台 |
| **包管理** | uv | 依赖管理 |

---

## 📦 快速开始

### 环境要求

- Python 3.11+
- MySQL 5.7+
- FFmpeg
- uv

### 1. 克隆仓库

```bash
git clone https://github.com/yourname/aidongman.git
cd aidongman
```

### 2. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env`：

```env
DEEPSEEK_API_KEY=sk-xxxx
VOLCANO_ARK_API_KEY=xxxx
ALIBABA_TTS_API_KEY=sk-xxxx
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=yourpassword
```

### 3. 初始化数据库

```bash
mysql -u root -p < data/aidongman.ddl
```

### 4. 安装依赖

```bash
uv sync
```

### 5. 运行

**CLI 模式：**

```bash
uv run aidongman create --name "我的短剧" --script my_script.txt
uv run aidongman run --project 1
uv run aidongman status --project 1
uv run aidongman list
```

**Web 管理台：**

```bash
uv run aidongman web --port 8080
# 打开 http://localhost:8080
```

**Mock 模式**（免 API 消耗，FFmpeg 本地生成测试素材）：

```yaml
# config/settings.yaml
video_generator:
  mock: true
```

---

## 📁 项目结构

```
aidongman/
├── config/
│   ├── settings.yaml              # 全局配置
│   └── default_prompt.yaml        # LLM Prompt 模板
├── src/
│   ├── agent/
│   │   ├── director_agent.py      # Agent 控制器 + 后端注册
│   │   ├── state.py               # 状态定义
│   │   ├── nodes.py               # 工作流节点
│   │   └── workflow.py            # 状态图 + 条件路由
│   ├── tools/
│   │   ├── base_tool.py           # 工具基类 + 可插拔注册
│   │   ├── script_analyzer.py     # 剧本分析 (DeepSeek)
│   │   ├── image_generator.py     # 图片生成
│   │   ├── video_generator.py     # 视频生成
│   │   ├── tts_synthesizer.py     # TTS 合成
│   │   ├── frame_extractor.py     # 尾帧提取
│   │   ├── video_compositor.py    # 合成+字幕
│   │   └── backends/
│   │       ├── volcano_video.py   # Seedance
│   │       ├── volcano_image.py   # Seedream
│   │       ├── alibaba_tts.py     # CosyVoice
│   │       ├── mock_video.py      # Mock 视频
│   │       └── mock_image.py      # Mock 图片
│   ├── models/
│   │   ├── character.py           # 角色 (外貌+性格+音色)
│   │   ├── scene.py               # 场景
│   │   ├── shot.py                # 分镜 (六要素+尾帧标记)
│   │   └── enums.py               # 枚举
│   ├── llm/
│   │   ├── client.py              # LLM 客户端
│   │   ├── prompts.py             # 提示词模板
│   │   └── parsers.py             # JSON 解析+容错
│   ├── storage/
│   │   ├── db.py                  # MySQL 连接池
│   │   ├── config.py              # 配置管理
│   │   └── repositories.py        # CRUD
│   ├── utils/
│   │   ├── retry.py               # 重试装饰器
│   │   ├── file_utils.py          # 项目隔离路径
│   │   ├── srt_writer.py          # 字幕生成
│   │   └── validators.py          # 数据校验
│   ├── web/
│   │   ├── server.py              # FastAPI
│   │   └── static/index.html      # 管理台前端
│   └── cli/
│       ├── main.py                # CLI 入口
│       └── review.py              # 审核 TUI
├── data/
│   └── aidongman.ddl              # MySQL DDL
├── assets/                        # 运行时资产
│   └── project_{id}/              # 项目隔离
│       ├── chars/                 # 角色卡+场景图
│       ├── shots/                 # 分镜视频+尾帧
│       └── output/                # 最终视频
└── pyproject.toml
```

---

## 🎯 核心特性

- **双 Agent 协作** — DirectorAgent 管"拍什么"，VideoGenAgent 管"怎么拍"，LLM 动态决策
- **角色三维特征** — 外貌 + 性格 + 音色，作为可复用资产库
- **智能尾帧传递** — LLM 逐帧判断是否需要上一帧尾帧，连续动作传、场景切换断
- **动态参考图选择** — VideoGenAgent 每帧调 LLM 自主选参考图，非硬编码
- **可插拔后端** — ToolBackendRegistry 注册切换，Mock/真实 API 一键切换
- **项目级资产隔离** — 按 `project_{id}/` 隔离，同角色名不覆盖
- **容错降级** — 指数退避重试、单帧失败不阻塞、JSON 中文引号容错

---

## 🔌 Web API

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/projects` | 项目列表 |
| GET | `/api/projects/{id}` | 项目详情（角色/分镜/状态） |
| POST | `/api/projects` | 创建项目+上传剧本 |
| POST | `/api/projects/{id}/run` | 执行工作流 |
| GET | `/api/assets/{path}` | 资产文件服务 |

---

## 📝 License

MIT License

---

<p align="center">
  <sub>Built with LangGraph · DeepSeek · Seedance · Seedream · CosyVoice · FFmpeg</sub>
</p>
