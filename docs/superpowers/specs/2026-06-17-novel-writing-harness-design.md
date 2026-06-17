# 网络小说 AI 创作平台 — 设计规格

## 概述

一个基于 DeepSeek API 的网文创作工具，通过工程化流水线（Harness）驱动小说逐章生成。用户描述故事想法 → AI 生成大纲框架 → 用户填写细节 → 系统按大纲逐章生成 → 用户审核 → 完本。

核心目标：
- 每一章内容符合大纲安排
- 字数误差控制在 ±20% 以内
- 文风自然，消除 AI 写作痕迹
- 支持逐章审核和批量生成两种模式

---

## 技术栈

| 层 | 选型 |
|---|------|
| 前端 | Vue 3 + Vite + Element Plus |
| 后端 | Python FastAPI |
| 数据库 | MySQL（本地或远程） |
| AI API | DeepSeek API（Chat Completions） |
| 部署 | 本地开发环境，`docker-compose` 可选 |

---

## 数据模型

### Project（项目）
```
id          UUID      主键
name        VARCHAR   项目名/书名
genre       VARCHAR   题材标签
description TEXT      故事概述
status      ENUM      planning / writing / completed
created_at  DATETIME
updated_at  DATETIME
```

### OutlineNode（大纲节点 — 三层树）
```
id              UUID      主键
project_id      FK        → Project
parent_id       FK        → OutlineNode (nullable，根节点为 null)
level           ENUM      volume / chapter / section
title           VARCHAR   节点标题
summary         TEXT      内容摘要/剧情要点
sort_order      INT       同级排序
target_word_count INT     目标字数（section 级设定，向上汇总）
notes           TEXT      用户备注
created_at      DATETIME
updated_at      DATETIME
```

三层关系：volume(parent=null) → chapter(parent=volume) → section(parent=chapter)。字数目标设定在 section 级，逐节向上汇总到 chapter 和 volume。

### Chapter（生成成品）
```
id                  UUID      主键
outline_node_id     FK        → OutlineNode (一对一，对应 chapter 级节点)
content             LONGTEXT  生成的正文章节内容
actual_word_count   INT       实际中文字数
status              ENUM      planned / drafting / in_review / approved / rejected
generation_version  INT       生成版本号（同一章可多次生成）
retry_count         INT       重试次数
created_at          DATETIME
updated_at          DATETIME
```

Chapter 与 OutlineNode（chapter 级）一一对应。同一大纲章节可以有多个 Chapter 版本（拒稿后重写）。

### GenerationLog（生成日志）
```
id              UUID      主键
chapter_id      FK        → Chapter
stage           ENUM      context_assemble / draft_generate / style_review / word_count_check
prompt_snapshot TEXT      该阶段使用的完整 prompt
completion_text TEXT      API 返回原文
tokens_in       INT       输入 token 数
tokens_out      INT       输出 token 数
cost            DECIMAL   估算费用（元）
duration_ms     INT       耗时（毫秒）
status          ENUM      success / error
error_message   TEXT
created_at      DATETIME
```

### StyleProfile（风格配置）
```
id          UUID      主键
project_id  FK        → Project
name        VARCHAR   配置名称
rules_json  JSON      规则集（见下方 schema）
is_default  BOOLEAN   是否为项目默认配置
created_at  DATETIME
```

`rules_json` schema：
```json
{
  "tone": "第三人称，快节奏，轻佻",
  "banned_patterns": ["思索片刻", "微微一愣"],
  "banned_patterns_enabled": true,
  "dialogue_rules": "男主话少行动派；反派话多自大；路人简短口语化",
  "sentence_rules": "打斗段落短句为主，日常段落正常节奏",
  "custom_instructions": ""
}
```

---

## 核心模块：章节生成流水线（Harness）

### 状态机

```
planned → drafting → in_review → approved
                 ↘    ↓ rejected  ↗
                  ↓   (重走流水线)
                 rejected
```

非正常状态：
- `planned` → 大纲已建立，未开始生成
- `drafting` → 流水线执行中
- `in_review` → 等待人工审核
- `approved` → 审核通过，锁定
- `rejected` → 审核驳回，可重新生成

### 阶段详解

#### 阶段 1：上下文组装（Context Assembler）

**输入**：目标 chapter 的 OutlineNode ID

**流程**：
1. 查询本 chapter 下所有 section 节点（标题 + 摘要 + 目标字数）
2. 查询前 3 章的摘要（仅取 chapter 级 summary，不加载全文，避免上下文膨胀）
3. 查当前 project 的激活 StyleProfile
4. 查询本卷（volume）的标题和整体剧情线
5. 构建 System Prompt：

```
system: 你是资深网络小说作家，笔名「{pen_name}」。你精通{genre}类网文的写作。
        {style_instructions}
        {banned_patterns_instructions}

        本次写作任务：
        - 卷：{volume_title}
        - 章：{chapter_title}（{chapter_summary}）
        - 本章分为 {n} 节，每节要点如下：
          {#each sections}
          · {section_title}：{section_summary}（目标 ~{word_count} 字）
          {/each}
        - 前情提要（近3章概要）：{recent_summaries}

        重要：严格按照每节要点来写，在每节开头标注「## {section_title}」。
        总字数目标：{total_target} 字。每节字数分别控制在各自目标 ±20%。
```

**输出**：结构化的 System Prompt + User Message

#### 阶段 2：草稿生成（Draft Generator）

**输入**：阶段 1 的 Prompt

**流程**：
1. 调用 DeepSeek Chat Completions API（temperature 0.7 ~ 0.85，保留创作随机性）
2. 将 chapter 状态置为 `drafting`
3. 解析返回内容，按 `## section_title` 分割各节
4. 写入 Chapter.content
5. 记录 GenerationLog（stage=draft_generate，含完整 prompt、返回、token 统计）

**输出**：Chapter 实体（含正文）+ GenerationLog

#### 阶段 3：风格审查（Style Reviewer）

**输入**：阶段 2 生成的 Chapter.content + StyleProfile

**流程**：
1. 本地规则引擎扫描（Banned Patterns）：
   - 初始化时从 `resources/banned_patterns.json` 加载预设 banned 列表
   - 合并项目 StyleProfile 中的 `banned_patterns` 和 `banned_patterns_enabled`（关闭则跳过本地扫描）
   - 对正文逐段扫描，生成 `[{line, pattern, reason}]` 报告
2. AI 辅助审查（简单、快速的审查 Prompt，轻量）：
   ```
   system: 你是一位严格的网文编辑。审查以下文本，只指出以下3类问题（直接列出行号和原文，不超过200字）：
           1. 连续3句以上结构相同的句子
           2. 角色对话风格雷同
           3. 明显的AI套话（"在这个世界中""然而XX并不知道""与此同时"等）
   ```
   区别：本地 Banned 扫描可控、精确；AI 审查覆盖语义层面。错误和改进建议用中文输出，非 JSON，直接显示在 UI 中。
3. 合为一份审查报告存入 `revision_notes`（暂存 Chapter 表 JSON 列或独立 Revision 表）

**输出**：审查报告（问题列表 + 建议）

#### 阶段 4：字数校验（Word Count Check）

**输入**：Chapter.content 的实际字数 + OutlineNode 的目标字数

**流程**：
1. 本地统计中文字数（正则 `[一-鿿]` 匹配汉字计数）
2. 对比目标字数，计算偏差百分比
3. 偏差在 ±20% 以内 → 通过，进入阶段 5
4. 偏差超过 ±20%：
   - 不足 → 调用 API 做定向扩展（指定每节需增加的要点 → 最多 25% 扩展）
   - 超出 → 调用 API 做精简（指定每节需压缩的段落 → 最多 25% 缩减）
   - 调整后再次校验，仍不通过则在报告中标注警告
5. 记录 GenerationLog（stage=word_count_check）

**输出**：字数报告 + 可选调整后的正文

#### 阶段 5：提交审核（Review Submission）

**流程**：
1. Chapter.status → `in_review`
2. 返回完整数据给前端（正文 + 审查报告 + 字数统计）
3. 人在前端审核工作台决策：
   - **通过** → status → `approved`，可继续生成下一章
   - **拒绝** → status → `rejected`，用户可选择：
     - 重新生成（retry_count += 1，重跑流水线）
     - 手动编辑后再提交
   - **手动编辑** → 自由修改正文后再通过

### 批量模式

- 配置项：`batch_threshold`（连续通过 N 章后启用，默认 3）
- 批量模式下，阶段 5 跳过人工审核，直接 `approved`
- 批量仍保留 GenerationLog 和审查报告，可在历史中回溯查看
- 任意章节字数偏差过大或风格审查红色告警时，自动退出批量模式

---

## 去 AI 味儿系统

### 第一层：Prompt 风格指令

每次生成草稿的 System Prompt 中注入写作铁律（见阶段 1）。StyleProfile 中的 `custom_instructions` 追加到铁律之后。

### 第二层：Banned Patterns 引擎

本地正则扫描，不消耗 API。预设 bans 从 `resources/banned_patterns.json` 加载：

```json
[
  ["在这个.*的世界", "开篇套话"],
  ["然而.{1,5}并不知道", "上帝视角预告"],
  ["与此(同时|同时刻)", "作文连接词"],
  ["总(而言之|的来说)", "作文连接词"],
  ["值得(一提|注意)的是", "AI口癖"],
  ["不(禁|由).{1,5}(起来|地)", "AI万能句式"],
  ["充满了.{1,10}(气息|氛围|感觉)", "空洞描写"],
  ["(微微|轻轻|缓缓).{1,3}(一|地)", "动作描写套路"],
  ["(心中|内心|脑海里).{1,10}(想|道|闪过)", "心理描写套路"],
  ["(只见|只听到|只感觉)", "AI叙事口癖"],
  ["随着.{1,10}(的|地)", "万能状语"],
  ["不(得|由)不(说|承认)", "作者强行评论"]
]
```

项目 StyleProfile 可叠加自定义 banned patterns。

### 第三层：风格配置文件

StyleProfile 以 JSON 存储，项目间可复用。新建项目时提供 3-5 个预设模板（爽文快节奏、古风文雅、都市轻小说等），也可自定义。

---

## API 设计

所有接口前缀 `/api/v1`

### 项目管理
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /projects | 项目列表 |
| POST | /projects | 创建项目 |
| GET | /projects/{id} | 项目详情 |
| PUT | /projects/{id} | 更新项目 |
| DELETE | /projects/{id} | 删除项目 |

### 大纲管理
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /projects/{id}/outline | 获取完整大纲树 |
| POST | /projects/{id}/outline | 添加大纲节点 |
| PUT | /outline/{id} | 更新节点 |
| DELETE | /outline/{id} | 删除节点（级联删除子节点）|
| PUT | /outline/reorder | 拖拽排序 |

### AI 辅助（大纲阶段）
| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /projects/{id}/outline/suggest | 根据项目描述 AI 建议大纲框架 |

### 章节生成
| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /chapters/generate/{outline_node_id} | 启动完整流水线 |
| GET | /chapters/{id} | 获取章节详情（含审查报告）|
| POST | /chapters/{id}/approve | 审核通过 |
| POST | /chapters/{id}/reject | 驳回重写 |
| PUT | /chapters/{id}/content | 手动编辑保存 |
| GET | /chapters/{id}/logs | 查看生成日志 |

### 风格管理
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /projects/{id}/styles | 项目的风格配置列表 |
| POST | /projects/{id}/styles | 新建风格配置 |
| PUT | /styles/{id} | 更新风格配置 |
| GET | /styles/presets | 预设风格模板列表 |

### 项目设置
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /projects/{id}/settings | 获取设置 |
| PUT | /projects/{id}/settings | 更新设置（API key、batch threshold 等）|

### 导出
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /projects/{id}/export | 导出全文（TXT/Markdown）|

---

## 前端页面

### 1. 项目看板（首页 `/` ）
- 卡片网格展示所有项目
- 每张卡片：书名、题材、进度（已完成/总章数）、状态
- 新建项目按钮 → 弹出创建对话框（书名、题材、一句话描述 → AI 建议大纲）
- 点击卡片进入大纲编辑器

### 2. 大纲编辑器（`/project/:id/outline`）
- 左侧：三层大纲树（Element Plus Tree 组件），支持右键菜单增删、拖拽排序
- 右侧：选中节点后编辑详情（标题、摘要、目标字数、备注）
- 章节级节点显示状态标识（planned/drafting/in_review/approved）
- 底部操作栏：[AI 建议大纲] [生成下一章] [导出]

### 3. 章节审核工作台（`/project/:id/review/:chapterId`）
- 左侧：渲染后的章节正文（Markdown 渲染），问题段落黄色/红色高亮
- 右侧面板：
  - 字数统计卡片（实际/目标/偏差）
  - AI 味儿检测报告（Banned 扫描结果 + AI 审查意见）
  - 操作按钮：[通过] [拒绝并重写] [手动编辑]
- 手动编辑模式：纯文本 textarea（网文不需要富文本）

### 4. 项目设置页（`/project/:id/settings`）
- API Key 配置（加密存储，仅显示末尾 4 位）
- 风格 Profile 选择与管理
- 批量模式阈值设置
- 笔名设置

---

## 项目目录结构

```
Novel/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI 入口
│   │   ├── config.py                # 配置（环境变量读取）
│   │   ├── database.py              # MySQL 连接
│   │   ├── models/                  # SQLAlchemy 模型
│   │   │   ├── project.py
│   │   │   ├── outline.py
│   │   │   ├── chapter.py
│   │   │   └── style.py
│   │   ├── routers/                 # API 路由
│   │   │   ├── projects.py
│   │   │   ├── outlines.py
│   │   │   ├── chapters.py
│   │   │   ├── styles.py
│   │   │   └── export.py
│   │   ├── services/               # 业务逻辑
│   │   │   ├── harness.py          # 流水线编排（核心）
│   │   │   ├── context_builder.py  # 阶段1：上下文组装
│   │   │   ├── draft_generator.py  # 阶段2：草稿生成
│   │   │   ├── style_reviewer.py   # 阶段3：风格审查
│   │   │   ├── word_counter.py     # 阶段4：字数校验
│   │   │   └── deepseek_client.py  # DeepSeek API 封装
│   │   ├── engines/                 # 规则引擎
│   │   │   ├── banned_patterns.py  # 本地 banned 扫描
│   │   │   └── style_engine.py     # StyleProfile 处理
│   │   └── schemas/                 # Pydantic 请求/响应模型
│   ├── resources/
│   │   ├── banned_patterns.json     # 预设 banned 规则
│   │   └── style_presets.json       # 预设风格模板
│   ├── migrations/                  # Alembic 数据库迁移
│   ├── requirements.txt
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── views/
│   │   │   ├── Dashboard.vue        # 项目看板
│   │   │   ├── OutlineEditor.vue    # 大纲编辑器
│   │   │   ├── ReviewWorkbench.vue  # 章节审核工作台
│   │   │   └── ProjectSettings.vue  # 项目设置
│   │   ├── components/              # 可复用组件
│   │   ├── api/                     # Axios 请求封装
│   │   ├── router/
│   │   └── stores/                  # Pinia 状态管理
│   ├── package.json
│   └── vite.config.js
├── .env.example
├── docker-compose.yml               # MySQL + 后端 + 前端（可选）
└── README.md
```

---

## 错误处理策略

### DeepSeek API 调用
- 超时 120s，超时自动重试 1 次
- Rate Limit（429）退避重试 3 次，指数退避
- 其他 4xx/5xx 记录日志，返回前端错误信息
- 所有 API 错误写入 GenerationLog（status=error）

### 流水线中断
- 任何阶段失败时，Chapter 状态回退到 `planned`（或保留 `drafting` 供排查）
- 前端展示失败阶段和错误信息
- 用户可手动重试（从失败阶段重新开始，而非重跑整条流水线）

### 数据库
- 所有写操作在事务中
- OutlineNode 删除级联处理子节点和关联 Chapter

---

## 未来扩展点（本期不做）

- 多 AI 模型支持（可插拔适配器接口）
- 章节缓存与版本对比
- 定时自动生成（cron 触发）
- Webhook 通知（生成完成推送）
- 导出格式扩展（EPUB、PDF）
- 多人协作（暂不考虑）
