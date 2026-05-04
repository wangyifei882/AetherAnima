# AI 动漫短剧自动化生成系统 — 实现计划

> 基于 [PRD](./prd.md) 与 [TechDesign](./techdesign.md)，每个任务完成后打勾更新。

---

## 0. 项目基础设施

- [x] **0.1** 创建项目骨架：按 TechDesign §2 目录结构初始化所有包和模块 ✅
- [x] **0.2** 配置管理：实现 `config/settings.yaml` + Pydantic Settings 加载（含 .env 注入） ✅
- [x] **0.3** 数据库：编写 MySQL DDL 建表脚本（按 TechDesign §5 Schema） ✅
- [x] **0.4** 数据库访问层：实现 `db.py` 连接池 + `repositories.py` CRUD 封装 ✅
- [x] **0.5** 工具基类：实现 `BaseTool` 抽象类 + `ToolResult` 模型（按 TechDesign §3.2.3） ✅
- [x] **0.6** 工具后端注册机制：实现 `ToolBackendRegistry`（按 TechDesign §6.2） ✅
- [x] **0.7** 重试装饰器：实现 `@retry` 异步装饰器（指数退避，max 3 次，按 TechDesign §7） ✅
- [x] **0.8** CLI 入口骨架：Typer 主命令 + Rich 进度组件 + 人工审核 TUI 界面（按 TechDesign §9） ✅

---

## 1. 阶段一：剧本解析与规划 (Director Module)

- [x] **1.1** 数据模型定义：`Character`、`Shot`、`ShotPromptTemplate`（六要素）、`Project`、枚举类 ✅
- [x] **1.2** LLM 客户端封装：DeepSeek API 调用 + System Prompt 模板 ✅
- [x] **1.3** LLM 输出解析器：JSON 校验 + Schema 验证（`parsers.py`） ✅
- [x] **1.4** 剧本分析工具 `script_analyzer`：实现 LLM 调用 → 提取角色列表 + 分镜列表（FR-1.1, FR-1.2） ✅
- [x] **1.5** 分镜六要素 Prompt 模板：按 FR-1.4 规范生成结构化 Prompt ✅
- [x] **1.6** 决策节点 1 实现：分镜数量 >30 警告、角色数量 ==0 报错（validators.py） ✅
- [x] **1.7** 人工审核节点 `human_review`：Rich TUI 角色卡审核 + 分镜表审核界面（FR-1.3, FR-1.3.1） ✅
- [x] **1.8** 审核路由逻辑：审核通过 → 进入渲染；拒绝 → 返回重新生成（在 workflow.py 中实现） ✅

---

## 2. 阶段二：资产生成与管理 (Asset Management)

- [x] **2.1** 角色卡生成工具 `image_generator`：对接即梦 API（可插拔后端），生成角色三视图（FR-2.1） ✅
- [x] **2.2** 角色卡缓存逻辑：生成前检查 `character_registry`，命中则跳过（FR-2.1） ✅
- [x] **2.3** 角色卡决策逻辑：重试 3 次仍失败 → 标记失败不阻塞全局（PRD §2.5.3 决策节点 2） ✅
- [x] **2.4** 声音克隆工具 `voice_cloner`：对接阿里云 CosyVoice API（FR-2.4） ✅
- [x] **2.5** 声音映射表 `voice_registry`：角色名 → 音色 ID 持久化绑定（FR-2.2） ✅
- [x] **2.6** 资产持久化：角色卡保存到 `/assets/chars/`（FR-2.3） ✅
- [ ] **2.7** 角色卡与声音并行生成：用 asyncio 并行调用多个角色的生图/克隆（待优化）

---

## 3. 阶段三：核心渲染循环 (Execution Engine)

- [x] **3.1** LangGraph Agent 状态定义：`DirectorAgentState`（state.py） ✅
- [x] **3.2** LangGraph 工作流图构建：6 个节点 + 条件边（workflow.py） ✅
- [x] **3.3** 渲染循环节点 `render_shot_loop`：核心循环逻辑（nodes.py） ✅
- [x] **3.4** 双参考图组装逻辑：角色卡[] + 前一帧尾帧（FR-3.2.1） ✅
- [x] **3.5** 视频生成工具 `video_generator`：对接即梦 API（可插拔），传入双参考图 ✅
- [x] **3.6** 尾帧提取工具 `frame_extractor`：FFmpeg 截取视频最后一帧（FR-3.3） ✅
- [x] **3.7** 尾帧垫图传递：分镜 N 尾帧 → 分镜 N+1 首帧参考 ✅
- [x] **3.8** TTS 合成工具 `tts_synthesizer`：对接阿里云语音 API（FR-3.4） ✅
- [x] **3.9** 音效库工具 `sound_effect_lib`：本地音效语义匹配（AI 生成兜底待接入）（FR-3.5） ✅
- [x] **3.10** 音效时间偏移记录：每个音效记录 offset（FR-3.5） ✅
- [x] **3.11** 分镜渲染决策逻辑：渲染失败重试 3 次 → 跳过不阻塞下一分镜 ✅
- [x] **3.12** 断点续传：LangGraph MemorySaver + DB checkpoint（待接 MySQLSaver） ✅
- [x] **3.13** 长期记忆读写：`character_registry` / `voice_registry` / `shot_assets_index` / `api_call_log` ✅

---

## 4. 阶段四：媒体后处理与合成 (Post-Processing)

- [x] **4.1** 视频合成工具 `video_compositor`：FFmpeg 按序拼接分镜视频（FR-4.1） ✅
- [x] **4.2** 音画对轨：配音音频与对应分镜画面同步合并 ✅
- [x] **4.3** 音效按偏移量嵌入：各分镜音效在指定时间偏移精准叠加 ✅
- [x] **4.4** SRT 字幕生成：读取分镜台词 → 生成时间轴对齐的 SRT 文件（srt_writer.py） ✅
- [x] **4.5** 字幕硬烧录：FFmpeg subtitles filter 烧录到最终视频（样式可配置） ✅
- [x] **4.6** 字幕样式可配置：YAML 中自定义字体/颜色/位置/描边 ✅
- [x] **4.7** 最终输出：生成完整 `.mp4` 文件至 `assets/output/` ✅
- [x] **4.8** 渲染失败处理：存在失败分镜时报告用户，仅合成成功分镜 ✅

---

## 5. DirectorAgent 主控制器

- [x] **5.1** DirectorAgent 主类：实现 `__init__` / `run()` / `resume()`（director_agent.py） ✅
- [x] **5.2** `run()` 流程：创建初始状态 → 调用 `graph.ainvoke()` → 返回输出路径 ✅
- [x] **5.3** `resume()` 流程：从 checkpoint 加载状态 → 从断点继续执行 ✅
- [x] **5.4** 工具初始化：8 个工具类均已实现 ✅

---

## 6. CLI 命令实现

- [x] **6.1** `aidongman create`：创建新项目，接收剧本文件 ✅
- [x] **6.2** `aidongman run`：运行完整工作流，接入 DirectorAgent.run ✅
- [x] **6.3** `aidongman resume`：从中断项目恢复，接入 DirectorAgent.resume ✅
- [x] **6.4** `aidongman status`：查看项目状态 ✅
- [x] **6.5** `aidongman list`：列出所有项目（DB 查询 + Rich 表格） ✅
- [x] **6.6** `aidongman review`：启动人工审核 TUI 界面（review.py Rich Panel） ✅

---

## 7. 非功能性需求

- [x] **7.1** 容错与重试：所有 API 调用统一接入 `@retry` 装饰器（NFR-1） ✅
- [x] **7.2** 磁盘空间检查：启动时检查可用空间 < 5GB 则警告（validators.py） ✅
- [ ] **7.3** API Rate Limit 控制：实现令牌桶限流器（待实现）
- [ ] **7.4** 内容安全过滤：接入即梦内置审核 + 阿里云内容安全（待接入第三方 API）
- [x] **7.5** 安全检查：.gitignore 排除 .env + 资产目录（TechDesign §13） ✅
- [x] **7.6** 日志系统：Python logging + `api_call_log` 表 + repositories.log_api_call ✅

---

## 8. 测试

- [ ] **8.1** `test_script_analyzer`：剧本分析单元测试
- [ ] **8.2** `test_workflow`：LangGraph 工作流集成测试
- [ ] **8.3** `test_tools`：各工具单元测试（至少覆盖 video_generator / frame_extractor / tts_synthesizer）
- [ ] **8.4** 端到端验收测试：按 PRD §5 五条验收标准逐一跑通

---

## 进度总览

| 阶段 | 总任务 | 已完成 | 进度 |
|------|-------|--------|------|
| 0. 项目基础设施 | 8 | 8 | 100% |
| 1. 剧本解析与规划 | 8 | 8 | 100% |
| 2. 资产生成与管理 | 7 | 6 | 86% |
| 3. 核心渲染循环 | 13 | 13 | 100% |
| 4. 媒体后处理与合成 | 8 | 8 | 100% |
| 5. DirectorAgent 主控制器 | 4 | 4 | 100% |
| 6. CLI 命令实现 | 6 | 6 | 100% |
| 7. 非功能性需求 | 6 | 4 | 67% |
| 8. 测试 | 4 | 0 | 0% |
| **合计** | **64** | **57** | **89%** |
