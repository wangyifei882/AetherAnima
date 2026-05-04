# 技术设计文档：AI 动漫短剧自动化生成系统 (TechDesign V1.0)

---

## 1. 技术栈选型

| 层级 | 技术 | 选型理由 |
|------|------|---------|
| **语言** | Python 3.11+ | AI/LLM 生态最完善，多模态库支持最全 |
| **Agent 框架** | LangGraph (LangChain) | 状态机编排、断点续传、检查点机制原生支持 |
| **LLM 推理** | DeepSeek (deepseek-chat / deepseek-reasoner) | 剧本理解、分镜拆解、Prompt 生成，国产模型性价比高 |
| **生图 API** | 可插拔：即梦 (Jimeng) / Stable Diffusion | 角色卡三视图生成，即梦支持角色一致性保持 |
| **视频生成 API** | 可插拔：即梦 (Jimeng) / Kling | 分镜视频生成，支持首帧参考 / 图生视频 |
| **TTS / 音色克隆** | 可插拔：阿里云语音 (CosyVoice / SAMbert) | 角色配音 + 音色克隆，中文语音效果领先 |
| **音效** | 本地音效库 + 可插拔 AudioCraft | 音效匹配与 AI 生成 |
| **视频后处理** | FFmpeg (通过 ffmpeg-python) | 音画合成、字幕烧录、尾帧提取 |
| **持久化存储** | MySQL + LangGraph Checkpointer | 项目状态、资产注册表、断点续传 |
| **配置管理** | Pydantic Settings + YAML | 项目配置、API Key 管理 |
| **CLI 交互** | Typer + Rich | 命令行界面，进度条、审核交互 |
| **异步并发** | asyncio + aiohttp | 批量 API 调用、超时重试 |

---

## 2. 项目目录结构

```
aidongman/
├── config/
│   ├── settings.yaml              # 全局配置（API Key、模型参数）
│   └── default_prompt.yaml        # 默认提示词模板
│
├── src/
│   ├── __init__.py
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── director_agent.py      # AI 导演 Agent 主类
│   │   ├── state.py               # Agent 状态定义 (Pydantic)
│   │   ├── nodes.py               # LangGraph 节点函数
│   │   └── workflow.py            # LangGraph 工作流图构建
│   │
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── base_tool.py           # 工具基类 + 抽象接口
│   │   ├── script_analyzer.py     # 剧本分析工具
│   │   ├── image_generator.py     # 生图工具
│   │   ├── voice_cloner.py        # 音色克隆工具
│   │   ├── tts_synthesizer.py     # TTS 合成工具
│   │   ├── video_generator.py     # 视频生成工具
│   │   ├── frame_extractor.py     # 尾帧提取工具
│   │   ├── sound_effect_lib.py    # 音效库工具
│   │   └── video_compositor.py    # 视频合成工具
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   ├── script.py              # 剧本数据结构
│   │   ├── character.py           # 角色数据结构
│   │   ├── shot.py                # 分镜数据结构
│   │   ├── project.py             # 项目数据结构
│   │   └── enums.py               # 枚举定义（状态、运镜类型等）
│   │
│   ├── storage/
│   │   ├── __init__.py
│   │   ├── db.py                  # MySQL 数据库连接管理
│   │   ├── repositories.py        # 数据访问层（CRUD）
│   │   └── migrations/            # 数据库迁移脚本
│   │
│   ├── llm/
│   │   ├── __init__.py
│   │   ├── client.py              # LLM 客户端封装
│   │   ├── prompts.py             # 系统 Prompt 模板
│   │   └── parsers.py             # LLM 输出解析器（JSON 校验）
│   │
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── retry.py               # 重试装饰器
│   │   ├── file_utils.py          # 文件路径管理
│   │   └── validators.py          # 数据校验
│   │
│   └── cli/
│       ├── __init__.py
│       ├── main.py                # CLI 入口 (Typer)
│       └── review.py              # 人工审核交互界面
│
├── assets/                        # 项目资产存储（运行时生成）
│   ├── chars/                     # 角色卡图片
│   ├── shots/                     # 分镜视频
│   ├── audio/                     # TTS 音频 + 音效
│   └── output/                    # 最终输出视频
│
├── data/
│   └── aidongman.ddl              # MySQL DDL 建表脚本
│
├── tests/
│   ├── test_script_analyzer.py
│   ├── test_workflow.py
│   └── test_tools.py
│
├── pyproject.toml
├── README.md
└── prd.md
```

---

## 3. 核心架构

### 3.1 系统分层架构

```
┌───────────────────────────────────────────────────────────┐
│                     CLI / 交互层                           │
│                  (Typer + Rich TUI)                        │
└──────────────────────┬────────────────────────────────────┘
                       │
┌──────────────────────▼────────────────────────────────────┐
│                    Agent 编排层                            │
│              (DirectorAgent + LangGraph)                   │
│                                                           │
│  节点: 解析剧本 → 生成角色卡 → 人工审核 → 逐帧渲染 → 合成   │
└──────────────────────┬────────────────────────────────────┘
                       │ 调用
┌──────────────────────▼────────────────────────────────────┐
│                     工具层                                 │
│         (script_analyzer, video_generator, ...)            │
│                                                           │
│  每个工具实现 BaseTool 接口，独立可替换                      │
└───────────┬─────────────────────────────┬─────────────────┘
            │ 调用                        │ 调用
┌───────────▼──────────┐    ┌─────────────▼────────────────┐
│    第三方 API 层      │    │     本地处理层                │
│  DeepSeek / 即梦 /   │    │ FFmpeg / 音效库 / 文件系统     │
│  阿里云 / 本地音效    │    │                              │
└──────────────────────┘    └──────────────────────────────┘
            │
┌───────────▼───────────────────────────────────────────────┐
│                     持久化层                               │
│            MySQL (State + Registry + Log)                 │
└───────────────────────────────────────────────────────────┘
```

### 3.2 核心类定义

#### 3.2.1 Agent 状态 (State)

```python
from pydantic import BaseModel, Field
from typing import Optional

class DirectorAgentState(BaseModel):
    """LangGraph 的状态定义，贯穿整个工作流"""

    # 输入
    raw_script: str

    # 剧本解析结果
    characters: list[Character] = Field(default_factory=list)
    shots: list[Shot] = Field(default_factory=list)

    # 资产注册表
    character_cards: dict[str, str] = Field(default_factory=dict)  # 角色名 → 图片路径
    voice_ids: dict[str, str] = Field(default_factory=dict)        # 角色名 → 音色 ID

    # 渲染进度
    current_shot_index: int = 0
    last_frame_path: Optional[str] = None
    shot_assets: dict[int, ShotAssets] = Field(default_factory=dict)

    # 最终输出
    output_video_path: Optional[str] = None

    # 人工审核状态
    review_status: str = "pending"  # pending / approved / rejected
```

#### 3.2.2 数据模型

```python
class Character(BaseModel):
    name: str
    description: str          # 从剧本提取的外貌描述
    prompt: str               # 生图专用 Prompt
    role_type: str            # protagonist / supporting / minor

class ShotPromptTemplate(BaseModel):
    """分镜六要素"""
    camera_movement: str      # 镜头运镜
    character_action: str     # 角色动作
    expression: str           # 表情神态
    dialogue: str             # 台词内容
    sound_effects: str        # 音效描述
    subtitle_config: SubtitleConfig  # 字幕要求

class Shot(BaseModel):
    index: int
    scene_description: str
    characters_in_shot: list[str]    # 出场角色名列表
    prompt: ShotPromptTemplate
    status: ShotStatus = ShotStatus.PENDING

class ShotAssets(BaseModel):
    video_path: Optional[str] = None
    audio_path: Optional[str] = None
    sound_effect_paths: list[tuple[str, float]] = Field(default_factory=list)
    tail_frame_path: Optional[str] = None
```

#### 3.2.3 工具基类

```python
from abc import ABC, abstractmethod

class BaseTool(ABC):
    """所有工具的基类，定义统一接口"""

    name: str
    description: str

    @abstractmethod
    async def execute(self, **kwargs) -> ToolResult:
        """执行工具"""
        pass

    @abstractmethod
    def get_input_schema(self) -> dict:
        """返回输入参数 Schema，供 Agent 自动推理"""
        pass

class ToolResult(BaseModel):
    success: bool
    data: Any = None
    error: Optional[str] = None
    retry_count: int = 0
```

#### 3.2.4 DirectorAgent 主类

```python
class DirectorAgent:
    """AI 导演 Agent — 系统核心控制器"""

    def __init__(self, config: ProjectConfig):
        self.config = config
        self.tools: dict[str, BaseTool] = self._init_tools()
        self.graph = self._build_workflow_graph()
        self.db = get_db_session(config.project_id)

    def _init_tools(self) -> dict[str, BaseTool]:
        return {
            "script_analyzer": ScriptAnalyzer(self.config),
            "image_generator": ImageGenerator(self.config),
            "voice_cloner": VoiceCloner(self.config),
            "tts_synthesizer": TTSSynthesizer(self.config),
            "video_generator": VideoGenerator(self.config),
            "frame_extractor": FrameExtractor(self.config),
            "sound_effect_lib": SoundEffectLib(self.config),
            "video_compositor": VideoCompositor(self.config),
        }

    async def run(self, script: str) -> str:
        """执行完整工作流，返回最终视频路径"""
        initial_state = DirectorAgentState(raw_script=script)
        result = await self.graph.ainvoke(initial_state)
        return result.output_video_path

    async def resume(self, project_id: str) -> str:
        """从断点恢复执行"""
        saved_state = self._load_state_from_db(project_id)
        result = await self.graph.ainvoke(saved_state)
        return result.output_video_path
```

---

## 4. Agent 工作流实现 (LangGraph)

### 4.1 工作流图

```
┌─────────┐
│  START   │
└────┬─────┘
     │
     ▼
┌─────────────┐
│ parse_script │──── 调用 script_analyzer 工具
│   (Node 1)   │     输出: characters[], shots[]
└──────┬──────┘
       │
       ▼
┌─────────────┐
│gen_char_cards│──── 并行调用 image_generator 工具
│   (Node 2)   │     输出: character_cards{}
└──────┬──────┘
       │
       ▼
┌─────────────┐
│clone_voices │──── 调用 voice_cloner 工具
│   (Node 3)   │     输出: voice_ids{}
└──────┬──────┘
       │
       ▼
┌─────────────┐
│human_review │──── 阻塞等待用户审核
│   (Node 4)   │     用户确认 → approved
└──────┬──────┘     用户拒绝 → 返回 Node 2 重新生成
       │ approved
       ▼
┌──────────────────┐
│ render_shot_loop │──── 逐分镜渲染循环 (条件边)
│    (Node 5)      │     IF shot_index < total → 继续
└──────┬───────────┘     ELSE → goto compose_final
       │ all done
       ▼
┌──────────────────┐
│ compose_final    │──── 调用 video_compositor 工具
│    (Node 6)      │     输出: output_video_path
└──────┬───────────┘
       │
       ▼
┌─────────┐
│  END     │
└─────────┘
```

### 4.2 工作流代码结构

```python
from langgraph.graph import StateGraph, END

def build_workflow() -> StateGraph:
    workflow = StateGraph(DirectorAgentState)

    # 添加节点
    workflow.add_node("parse_script", parse_script_node)
    workflow.add_node("gen_char_cards", gen_char_cards_node)
    workflow.add_node("clone_voices", clone_voices_node)
    workflow.add_node("human_review", human_review_node)
    workflow.add_node("render_shot_loop", render_shot_loop_node)
    workflow.add_node("compose_final", compose_final_node)

    # 添加边
    workflow.set_entry_point("parse_script")
    workflow.add_edge("parse_script", "gen_char_cards")
    workflow.add_edge("gen_char_cards", "clone_voices")
    workflow.add_edge("clone_voices", "human_review")

    # 审核节点的条件边
    workflow.add_conditional_edges(
        "human_review",
        route_after_review,
        {
            "approved": "render_shot_loop",
            "rejected": "gen_char_cards",
        }
    )

    # 渲染循环的条件边
    workflow.add_conditional_edges(
        "render_shot_loop",
        route_after_render,
        {
            "continue": "render_shot_loop",
            "done": "compose_final",
        }
    )

    workflow.add_edge("compose_final", END)

    return workflow.compile(
        checkpointer=MySQLSaver(get_db_connection())  # 断点续传，基于 MySQL
    )
```

### 4.3 渲染循环节点实现

```python
async def render_shot_loop_node(state: DirectorAgentState) -> dict:
    idx = state.current_shot_index
    shot = state.shots[idx]

    # 1. 组装参考图
    ref_images = [state.character_cards[name] for name in shot.characters_in_shot]
    if idx > 0 and state.last_frame_path:
        ref_images.append(state.last_frame_path)

    # 2. 组装完整 Prompt
    full_prompt = build_full_prompt(shot.prompt)

    # 3. 调用视频生成工具（带重试）
    video_result = await tools["video_generator"].execute(
        prompt=full_prompt,
        character_refs=ref_images[:-1] if len(ref_images) > 1 else ref_images,
        first_frame_ref=ref_images[-1] if len(ref_images) > 1 else None,
    )

    # 4. 提取尾帧
    tail_frame = await tools["frame_extractor"].execute(
        video_path=video_result.data
    )

    # 5. 生成 TTS（如有台词）
    audio_path = None
    if shot.prompt.dialogue:
        speaker = detect_speaker(shot)
        voice_id = state.voice_ids.get(speaker)
        audio_result = await tools["tts_synthesizer"].execute(
            text=shot.prompt.dialogue,
            voice_id=voice_id,
        )
        audio_path = audio_result.data

    # 6. 生成音效（如有描述）
    sfx_paths = []
    if shot.prompt.sound_effects:
        sfx_result = await tools["sound_effect_lib"].execute(
            description=shot.prompt.sound_effects,
            duration=shot.estimated_duration,
        )
        sfx_paths = sfx_result.data

    # 7. 更新状态
    state.shot_assets[idx] = ShotAssets(
        video_path=video_result.data,
        audio_path=audio_path,
        sound_effect_paths=sfx_paths,
        tail_frame_path=tail_frame.data,
    )
    state.last_frame_path = tail_frame.data
    state.current_shot_index = idx + 1

    # 8. 持久化状态（断点续传）
    save_shot_state_to_db(idx, state.shot_assets[idx])

    return state
```

---

## 5. 数据库 Schema

```sql
-- 项目表
CREATE TABLE projects (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    name TEXT NOT NULL,
    raw_script TEXT,
    status VARCHAR(32) DEFAULT 'draft',  -- draft / planning / assets / rendering / done / failed
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 角色表
CREATE TABLE characters (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    project_id BIGINT NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    prompt TEXT,
    role_type VARCHAR(32),
    card_image_path VARCHAR(512),
    voice_id VARCHAR(128),
    FOREIGN KEY (project_id) REFERENCES projects(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 分镜表
CREATE TABLE shots (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    project_id BIGINT NOT NULL,
    shot_index INT NOT NULL,
    scene_description TEXT,
    characters_json JSON,              -- JSON 数组: ["角色A", "角色B"]
    prompt_json JSON,                  -- JSON: 六要素 Prompt
    status VARCHAR(32) DEFAULT 'pending', -- pending / rendering / success / failed
    video_path VARCHAR(512),
    audio_path VARCHAR(512),
    tail_frame_path VARCHAR(512),
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES projects(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 音效表
CREATE TABLE shot_sound_effects (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    shot_id BIGINT NOT NULL,
    file_path VARCHAR(512) NOT NULL,
    time_offset DECIMAL(10,3) NOT NULL,  -- 秒
    FOREIGN KEY (shot_id) REFERENCES shots(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- API 调用日志表
CREATE TABLE api_call_log (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    project_id BIGINT NOT NULL,
    tool_name VARCHAR(64) NOT NULL,
    shot_index INT,
    input_summary TEXT,
    success TINYINT,                    -- 0 / 1
    error_message TEXT,
    duration_ms INT,
    retry_count INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES projects(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- LangGraph Checkpoint 表（框架自动管理，适配 MySQL）
CREATE TABLE checkpoints (
    thread_id VARCHAR(255) NOT NULL,
    checkpoint_ns VARCHAR(255) NOT NULL DEFAULT '',
    checkpoint_id VARCHAR(255) NOT NULL,
    parent_checkpoint_id VARCHAR(255),
    checkpoint LONGBLOB NOT NULL,
    metadata LONGBLOB,
    PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

---

## 6. 工具层接口规范

### 6.1 各工具详细接口

#### `script_analyzer`
```python
class ScriptAnalyzer(BaseTool):
    name = "script_analyzer"
    description = "分析剧本，提取角色和分镜"

    async def execute(self, script: str) -> ToolResult:
        # 1. 调用 LLM 分析剧本
        response = await llm_client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": SCRIPT_ANALYZER_SYSTEM_PROMPT},
                {"role": "user", "content": script},
            ],
            response_format={"type": "json_object"},
        )
        # 2. 解析 JSON 输出
        data = json.loads(response.choices[0].message.content)
        # 3. 校验并返回
        return ToolResult(success=True, data=data)
```

#### `image_generator`
```python
class ImageGenerator(BaseTool):
    name = "image_generator"

    async def execute(
        self,
        prompt: str,
        style: str = "anime_character_sheet",
        negative_prompt: str = "",
    ) -> ToolResult:
        # 调用可插拔的图片生成后端
        backend = self._get_backend()  # sd / mj / dalle3
        image_bytes = await backend.generate(
            prompt=prompt,
            style=style,
            negative_prompt=negative_prompt,
        )
        path = save_image_to_assets(image_bytes)
        return ToolResult(success=True, data=path)
```

#### `video_generator`
```python
class VideoGenerator(BaseTool):
    name = "video_generator"

    async def execute(
        self,
        prompt: str,
        character_refs: list[str],     # 角色卡路径列表
        first_frame_ref: str | None,   # 尾帧参考图路径
        duration: float = 5.0,
        resolution: str = "1080p",
    ) -> ToolResult:
        backend = self._get_backend()  # jimeng / kling
        video_bytes = await backend.generate(
            prompt=prompt,
            image_refs=character_refs,
            first_frame=first_frame_ref,
            duration=duration,
            resolution=resolution,
        )
        path = save_video_to_assets(video_bytes)
        return ToolResult(success=True, data=path)
```

#### `voice_cloner`
```python
class VoiceCloner(BaseTool):
    name = "voice_cloner"

    async def execute(
        self,
        sample_path: str,
        character_name: str,
    ) -> ToolResult:
        backend = self._get_backend()  # alibaba / cosyvoice
        voice_id = await backend.clone_voice(
            name=character_name,
            audio_file_path=sample_path,
        )
        return ToolResult(success=True, data=voice_id)
```

#### `tts_synthesizer`
```python
class TTSSynthesizer(BaseTool):
    name = "tts_synthesizer"

    async def execute(
        self,
        text: str,
        voice_id: str,
        speed: float = 1.0,
    ) -> ToolResult:
        backend = self._get_backend()
        audio_bytes = await backend.synthesize(
            text=text,
            voice_id=voice_id,
            speed=speed,
        )
        path = save_audio_to_assets(audio_bytes)
        return ToolResult(success=True, data=path)
```

#### `frame_extractor`
```python
class FrameExtractor(BaseTool):
    name = "frame_extractor"

    async def execute(self, video_path: str) -> ToolResult:
        import ffmpeg
        output_path = video_path.replace(".mp4", "_tail.jpg")
        (
            ffmpeg
            .input(video_path, ss="-00:00:00.001")
            .output(output_path, vframes=1, update=1)
            .run(overwrite_output=True)
        )
        return ToolResult(success=True, data=output_path)
```

#### `sound_effect_lib`
```python
class SoundEffectLib(BaseTool):
    name = "sound_effect_lib"

    async def execute(
        self,
        description: str,
        duration: float,
    ) -> ToolResult:
        # 1. 先查本地音效库（基于语义向量相似度匹配）
        match = self._search_local_library(description)
        if match:
            return ToolResult(success=True, data=[(match.path, 0.0)])

        # 2. 无匹配则调用 AI 音效生成
        backend = self._get_backend()  # audiocraft
        audio_bytes = await backend.generate(description, duration)
        path = save_audio_to_assets(audio_bytes)
        return ToolResult(success=True, data=[(path, 0.0)])
```

#### `video_compositor`
```python
class VideoCompositor(BaseTool):
    name = "video_compositor"

    async def execute(
        self,
        video_paths: list[str],
        audio_paths: list[str],
        subtitle_srt: str | None,
        sound_effects: list[tuple[str, float]],
    ) -> ToolResult:
        import ffmpeg

        # 1. 拼接视频
        concat_input = "|".join(video_paths)
        # 2. 合并音频
        # 3. 烧录字幕
        # 4. 嵌入音效（按偏移量）
        output_path = f"assets/output/final_{timestamp()}.mp4"
        # ... FFmpeg 命令链

        return ToolResult(success=True, data=output_path)
```

### 6.2 工具后端注册机制

```python
# 工具可插拔：在 config/settings.yaml 中配置后端

class ToolBackendRegistry:
    """工具后端注册表"""

    _backends = {}

    @classmethod
    def register(cls, tool_name: str, backend_name: str, backend_class):
        cls._backends.setdefault(tool_name, {})
        cls._backends[tool_name][backend_name] = backend_class

    @classmethod
    def get(cls, tool_name: str, backend_name: str):
        return cls._backends[tool_name][backend_name]()

# 使用示例：
# config: video_generator_backend: kling
# tool = VideoGenerator()
# backend = tool._get_backend()  # 根据配置自动选择 JimengBackend
```

---

## 7. 重试机制

```python
import asyncio
from functools import wraps

def retry(max_retries: int = 3, backoff: float = 1.0):
    """异步重试装饰器"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            last_error = None
            for attempt in range(max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    last_error = e
                    if attempt < max_retries:
                        wait_time = backoff * (2 ** attempt)
                        logger.warning(
                            f"[{func.__name__}] 第 {attempt + 1} 次失败，"
                            f"{wait_time:.1f}s 后重试: {e}"
                        )
                        await asyncio.sleep(wait_time)
            return ToolResult(
                success=False,
                error=f"失败 {max_retries + 1} 次: {last_error}",
                retry_count=max_retries,
            )
        return wrapper
    return decorator

# 使用：
# @retry(max_retries=3, backoff=2.0)
# async def execute(self, ...):
#     ...
```

---

## 8. 关键流程时序图

### 8.1 完整工作流时序

```
用户           CLI              DirectorAgent         工具层           第三方API
 │              │                   │                  │                 │
 │ 输入剧本      │                   │                  │                 │
 │─────────────>│                   │                  │                 │
 │              │  run(script)       │                  │                 │
 │              │──────────────────>│                  │                 │
 │              │                   │                  │                 │
 │              │                   │ parse_script_node│                 │
 │              │                   │─────────────────>│                 │
 │              │                   │  调用 LLM 分析    │                 │
 │              │                   │                  │ ───────────────>│
 │              │                   │<─────────────────│<────────────────│
 │              │                   │ characters[],     │                 │
 │              │                   │ shots[]           │                 │
 │              │                   │                  │                 │
 │              │                   │ gen_char_cards   │                 │
 │              │                   │─────────────────>│                 │
 │              │                   │ [并行] 生成角色卡  │                 │
 │              │                   │                  │ ───────────────>│
 │              │                   │<─────────────────│<────────────────│
 │              │                   │                  │                 │
 │              │                   │ clone_voices     │                 │
 │              │                   │─────────────────>│                 │
 │              │                   │ 克隆音色          │ ───────────────>│
 │              │                   │<─────────────────│<────────────────│
 │              │                   │                  │                 │
 │              │  <<< 人工审核 >>> │                  │                 │
 │              │<─────────────────│                  │                 │
 │ 审核确认      │                  │                  │                 │
 │─────────────>│─────────────────>│                  │                 │
 │              │                   │                  │                 │
 │              │                   │ render_loop N=1  │                 │
 │              │                   │─────────────────>│                 │
 │              │                   │ 视频生成(角色卡)   │ ───────────────>│
 │              │                   │ TTS 配音          │ ───────────────>│
 │              │                   │ 提取尾帧(本地)     │                 │
 │              │                   │<─────────────────│                 │
 │              │                   │                  │                 │
 │              │                   │ render_loop N=2  │                 │
 │              │                   │─────────────────>│                 │
 │              │                   │ 视频(角色卡+尾帧)  │ ───────────────>│
 │              │                   │ ... 循环至全部完成  │                 │
 │              │                   │                  │                 │
 │              │                   │ compose_final    │                 │
 │              │                   │─────────────────>│                 │
 │              │                   │ FFmpeg 合成       │ (本地处理)       │
 │              │                   │<─────────────────│                 │
 │              │<─────────────────│                  │                 │
 │ 输出视频路径  │                   │                  │                 │
 │<─────────────│                   │                  │                 │
```

### 8.2 断点续传流程

```
用户           CLI              DirectorAgent         MySQL
 │              │                   │                  │
 │ 恢复项目      │                   │                  │
 │─────────────>│                   │                  │
 │              │ resume(project_id) │                  │
 │              │──────────────────>│                  │
 │              │                   │ 读取 checkpoint  │
 │              │                   │─────────────────>│
 │              │                   │  current_shot=8  │
 │              │                   │<─────────────────│
 │              │                   │                  │
 │              │                   │ 跳过 shot 1-7    │
 │              │                   │ 从 shot 8 继续   │
 │              │                   │                  │
 │              │                   │ render_loop N=8  │
 │              │                   │─────────────────>│
 │              │                   │ ...              │
```

---

## 9. CLI 交互设计

```bash
# 创建新项目
$ aidongman create --name "对抗路故事" --script ./my_script.txt

# 运行完整工作流
$ aidongman run --project 1

# 恢复中断的项目
$ aidongman resume --project 1

# 查看项目状态
$ aidongman status --project 1
  项目: 对抗路故事
  状态: 渲染中 (7/15 分镜完成)
  已生成: 3 个角色卡, 7 个视频, 7 个音频
  已用时: 12m 34s

# 列出所有项目
$ aidongman list
```

人工审核交互（Rich TUI）：

```
╔═══════════════════════════════════════════════════╗
║  角色卡审核                                       ║
╠═══════════════════════════════════════════════════╣
║  [1] 元歌          [显示图片]        ✅ 通过       ║
║  [2] 赵怀真        [显示图片]        ✅ 通过       ║
║  [3] 猪老板        [显示图片]        ❌ 重新生成   ║
╠═══════════════════════════════════════════════════╣
║  全部分镜: 12 个 | 已确认: 2 | 待处理: 1           ║
║                                                   ║
║  操作: [A] 全部通过  [R] 重新生成  [Q] 中止        ║
╚═══════════════════════════════════════════════════╝
```

---

## 10. 配置管理

```yaml
# config/settings.yaml

llm:
  provider: deepseek
  model: deepseek-chat
  api_key: ${DEEPSEEK_API_KEY}
  temperature: 0.7
  max_tokens: 4096

image_generator:
  provider: jimeng                      # jimeng / stable_diffusion
  api_key: ${JIMENG_API_KEY}
  style_preset: anime_character_sheet
  resolution: 1024x1024

video_generator:
  provider: jimeng                      # jimeng / kling
  api_key: ${JIMENG_API_KEY}
  resolution: 1080p
  default_duration: 5.0
  max_retries: 3

tts:
  provider: alibaba                     # alibaba / cosyvoice
  api_key: ${ALIBABA_TTS_API_KEY}
  voice_clone_model: cosyvoice-v1
  default_speed: 1.0

paths:
  assets_dir: ./assets
  chars_dir: ./assets/chars
  shots_dir: ./assets/shots
  audio_dir: ./assets/audio
  output_dir: ./assets/output
  db_host: ${MYSQL_HOST:localhost}
  db_port: ${MYSQL_PORT:3306}
  db_user: ${MYSQL_USER:root}
  db_password: ${MYSQL_PASSWORD:}
  db_name: aidongman

project:
  default_subtitle_font: "NotoSansSC-Regular"
  default_subtitle_size: 48
  default_subtitle_position: "bottom_center"
```

---

## 11. 错误处理策略

| 错误类型 | 处理策略 |
|---------|---------|
| LLM API 超时 | 指数退避重试 3 次，仍失败则提示用户检查网络 |
| 生图 API 返回模糊/不符合 | 自动调整 Prompt（添加 negative prompt），最多重试 3 次 |
| 视频生成超时 | 视频生成通常耗时较长（30s-5min），设置超时为 10min，超时后重试 |
| TTS 音色 ID 无效 | 检查 voice_registry，若无效则回退到默认音色并记录告警 |
| FFmpeg 合成失败 | 记录完整 FFmpeg 命令到日志，输出到 stderr，中止流程 |
| 磁盘空间不足 | 在启动时检查可用空间，低于 5GB 则警告用户 |
| 角色卡生成失败 | 不阻塞全局，标记失败，提供手动上传入口 |
| 单个分镜渲染失败 | 跳过该分镜，使用前一个尾帧作为下一分镜的参考，避免连锁断裂 |

---

## 12. 性能与成本估算

### 12.1 典型项目（12 分镜，3 个角色）

| 步骤 | 耗时 | API 调用成本估算 |
|------|------|-----------------|
| 剧本解析 (DeepSeek) | 5-10s | ¥0.01-0.05 |
| 角色卡生成 (×3, 即梦) | 30-60s | ¥0.15-0.30 |
| 音色克隆 (×3, 阿里) | 10-30s | ¥0.10-0.30 |
| 分镜视频生成 (×12, 即梦) | 6-30min | ¥1.20-3.60 |
| TTS 配音 (×8, 阿里) | 5-15s | ¥0.01-0.04 |
| 音效生成 (×5) | 10-30s | ¥0.00 (本地) 或 ¥0.10 |
| FFmpeg 合成 | 30-60s | ¥0.00 |
| **总计** | **约 8-32 分钟** | **约 ¥1.47-¥4.39** |

### 12.2 并发优化策略

- 角色卡生成：3 个角色 **并行** 调用
- 音色克隆：3 个角色 **并行** 调用
- 分镜渲染：受限于视频 API 的并发限制，通常 **串行** 执行
- TTS 配音：可与视频生成 **并行** 执行（异步任务）

---

## 13. 安全风险

| 风险 | 缓解措施 |
|------|---------|
| API Key 泄露 | 使用环境变量 + `.env` 文件，不硬编码，`.gitignore` 排除 |
| 恶意脚本注入 | LLM Prompt 中禁止执行代码，仅允许文本输出 |
| 大文件写入耗尽磁盘 | 启动前检查磁盘空间，定期清理临时文件 |
| 第三方 API 返回不当内容 | 启用内容安全过滤（即梦内置审核 / 阿里云内容安全） |
| 并发过多导致 API 限流 | 实现令牌桶限流器，遵守各 API 的 Rate Limit |
