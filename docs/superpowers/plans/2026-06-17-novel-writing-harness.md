# 网络小说 AI 创作平台 — 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建一个基于 DeepSeek API 的网文创作工具，通过工程化流水线驱动小说逐章生成，前端 Vue 3 + Element Plus，后端 FastAPI + MySQL。

**Architecture:** 前端通过 REST API 与后端通信。核心 Harness 模块按 5 阶段流水线处理章节生成：上下文组装 → 草稿生成 → 风格审查 → 字数校验 → 提交审核。规则引擎在本地扫描 AI 味儿 patterns，不消耗 API。

**Tech Stack:** Vue 3 + Vite + Element Plus + Pinia + Axios / FastAPI + SQLAlchemy + PyMySQL / MySQL / DeepSeek API

---

## Phase 1: 项目基础

### Task 1.1: 创建项目目录结构

- [ ] **Step 1: 创建所有目录**

```bash
mkdir -p backend/app/{models,routers,services,engines,schemas}
mkdir -p backend/resources
mkdir -p backend/migrations/versions
mkdir -p frontend/src/{views,components,api,router,stores,assets}
```

- [ ] **Step 2: 创建 .env.example**

文件: `.env.example`
```
DEEPSEEK_API_KEY=your_api_key_here
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=novel_harness
```

- [ ] **Step 3: 创建 .gitignore**

文件: `.gitignore`
```
.env
__pycache__/
*.pyc
node_modules/
dist/
.vite/
*.egg-info/
```

- [ ] **Step 4: Commit**

```bash
git add .
git commit -m "chore: scaffold project directory structure"
```

### Task 1.2: Docker Compose (MySQL)

- [ ] **Step 1: 创建 docker-compose.yml**

文件: `docker-compose.yml`
```yaml
version: '3.8'
services:
  mysql:
    image: mysql:8.0
    container_name: novel_mysql
    environment:
      MYSQL_ROOT_PASSWORD: ${MYSQL_PASSWORD:-novel123}
      MYSQL_DATABASE: ${MYSQL_DATABASE:-novel_harness}
    ports:
      - "3306:3306"
    volumes:
      - mysql_data:/var/lib/mysql
    command: --character-set-server=utf8mb4 --collation-server=utf8mb4_unicode_ci

volumes:
  mysql_data:
```

- [ ] **Step 2: Commit**

```bash
git add docker-compose.yml
git commit -m "chore: add docker-compose for MySQL"
```

### Task 1.3: Backend 入口与配置

**Files:**
- Create: `backend/requirements.txt`
- Create: `backend/app/__init__.py`
- Create: `backend/app/main.py`
- Create: `backend/app/config.py`

- [ ] **Step 1: 创建 requirements.txt**

文件: `backend/requirements.txt`
```
fastapi==0.111.0
uvicorn[standard]==0.30.1
sqlalchemy==2.0.30
pymysql==1.1.1
alembic==1.13.1
pydantic==2.7.3
pydantic-settings==2.3.3
python-dotenv==1.0.1
httpx==0.27.0
```

- [ ] **Step 2: 创建 app/__init__.py**

文件: `backend/app/__init__.py`
```python
```

- [ ] **Step 3: 创建 config.py**

文件: `backend/app/config.py`
```python
import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY", "")
    DEEPSEEK_BASE_URL: str = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")

    MYSQL_HOST: str = os.getenv("MYSQL_HOST", "localhost")
    MYSQL_PORT: int = int(os.getenv("MYSQL_PORT", "3306"))
    MYSQL_USER: str = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD: str = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DATABASE: str = os.getenv("MYSQL_DATABASE", "novel_harness")

    @property
    def database_url(self) -> str:
        return (
            f"mysql+pymysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}"
            f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}"
            "?charset=utf8mb4"
        )


settings = Settings()
```

- [ ] **Step 4: 创建 database.py**

文件: `backend/app/database.py`
```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True, pool_recycle=3600)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

- [ ] **Step 5: 创建 main.py**

文件: `backend/app/main.py`
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import projects, outlines, chapters, styles, export

app = FastAPI(title="Novel Harness", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(projects.router, prefix="/api/v1")
app.include_router(outlines.router, prefix="/api/v1")
app.include_router(chapters.router, prefix="/api/v1")
app.include_router(styles.router, prefix="/api/v1")
app.include_router(export.router, prefix="/api/v1")


@app.get("/api/health")
def health():
    return {"status": "ok"}
```

- [ ] **Step 6: 安装依赖并验证启动**

```bash
cd backend && pip install -r requirements.txt
python -c "from app.main import app; print('OK')"
```

Expected: `OK`

- [ ] **Step 7: Commit**

```bash
git add backend/
git commit -m "feat: add FastAPI entrypoint, config, and database connection"
```

### Task 1.4: 前端脚手架

- [ ] **Step 1: 初始化 Vite + Vue 3 项目**

```bash
cd frontend && npm create vite@latest . -- --template vue
```

- [ ] **Step 2: 安装依赖**

```bash
cd frontend && npm install && npm install element-plus @element-plus/icons-vue vue-router@4 pinia axios marked
```

- [ ] **Step 3: 配置 Vite 代理**

文件: `frontend/vite.config.js`
```javascript
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
```

- [ ] **Step 4: 创建 main.js 入口**

文件: `frontend/src/main.js`
```javascript
import { createApp } from 'vue'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import App from './App.vue'
import router from './router'
import { createPinia } from 'pinia'

const app = createApp(App)
app.use(ElementPlus)
app.use(router)
app.use(createPinia())

for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component)
}

app.mount('#app')
```

- [ ] **Step 5: 创建 App.vue**

文件: `frontend/src/App.vue`
```vue
<template>
  <router-view />
</template>
```

- [ ] **Step 6: 创建路由文件**

文件: `frontend/src/router/index.js`
```javascript
import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'Dashboard',
    component: () => import('../views/Dashboard.vue'),
  },
  {
    path: '/project/:id/outline',
    name: 'OutlineEditor',
    component: () => import('../views/OutlineEditor.vue'),
  },
  {
    path: '/project/:id/review/:chapterId',
    name: 'ReviewWorkbench',
    component: () => import('../views/ReviewWorkbench.vue'),
  },
  {
    path: '/project/:id/settings',
    name: 'ProjectSettings',
    component: () => import('../views/ProjectSettings.vue'),
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router
```

- [ ] **Step 7: 验证前端启动**

```bash
cd frontend && npm run dev
```

Expected: Vite dev server runs on localhost:5173

- [ ] **Step 8: Commit**

```bash
git add frontend/
git commit -m "feat: scaffold Vue 3 + Element Plus + Router + Pinia frontend"
```

---

## Phase 2: 数据层

### Task 2.1: SQLAlchemy 模型

- [ ] **Step 1: 创建 models/__init__.py**

文件: `backend/app/models/__init__.py`
```python
from app.models.project import Project
from app.models.outline import OutlineNode
from app.models.chapter import Chapter, GenerationLog
from app.models.style import StyleProfile
```

- [ ] **Step 2: 创建 Project 模型**

文件: `backend/app/models/project.py`
```python
import uuid
from datetime import datetime
from sqlalchemy import Column, String, Text, Enum, DateTime
from app.database import Base


class Project(Base):
    __tablename__ = "projects"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    genre = Column(String(100), nullable=False, default="")
    description = Column(Text, nullable=False, default="")
    pen_name = Column(String(100), nullable=False, default="佚名")
    status = Column(Enum("planning", "writing", "completed"), nullable=False, default="planning")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
```

- [ ] **Step 3: 创建 OutlineNode 模型**

文件: `backend/app/models/outline.py`
```python
import uuid
from datetime import datetime
from sqlalchemy import Column, String, Text, Integer, Enum, DateTime, ForeignKey
from app.database import Base


class OutlineNode(Base):
    __tablename__ = "outline_nodes"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    parent_id = Column(String(36), ForeignKey("outline_nodes.id", ondelete="CASCADE"), nullable=True)
    level = Column(Enum("volume", "chapter", "section"), nullable=False)
    title = Column(String(255), nullable=False)
    summary = Column(Text, nullable=False, default="")
    sort_order = Column(Integer, nullable=False, default=0)
    target_word_count = Column(Integer, nullable=False, default=3000)
    notes = Column(Text, nullable=False, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
```

- [ ] **Step 4: 创建 Chapter 模型**

文件: `backend/app/models/chapter.py`
```python
import uuid
from datetime import datetime
from sqlalchemy import Column, String, Text, Integer, Enum, DateTime, Float, ForeignKey
from app.database import Base


class Chapter(Base):
    __tablename__ = "chapters"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    outline_node_id = Column(String(36), ForeignKey("outline_nodes.id", ondelete="CASCADE"), nullable=False, unique=True)
    content = Column(Text, nullable=False, default="")
    actual_word_count = Column(Integer, nullable=False, default=0)
    status = Column(
        Enum("planned", "drafting", "in_review", "approved", "rejected"),
        nullable=False, default="planned"
    )
    generation_version = Column(Integer, nullable=False, default=0)
    retry_count = Column(Integer, nullable=False, default=0)
    revision_notes = Column(Text, nullable=False, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class GenerationLog(Base):
    __tablename__ = "generation_logs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    chapter_id = Column(String(36), ForeignKey("chapters.id", ondelete="CASCADE"), nullable=False, index=True)
    stage = Column(
        Enum("context_assemble", "draft_generate", "style_review", "word_count_check"),
        nullable=False
    )
    prompt_snapshot = Column(Text, nullable=False, default="")
    completion_text = Column(Text, nullable=False, default="")
    tokens_in = Column(Integer, nullable=False, default=0)
    tokens_out = Column(Integer, nullable=False, default=0)
    cost = Column(Float, nullable=False, default=0.0)
    duration_ms = Column(Integer, nullable=False, default=0)
    status = Column(Enum("success", "error"), nullable=False, default="success")
    error_message = Column(Text, nullable=False, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
```

- [ ] **Step 5: 创建 StyleProfile 模型**

文件: `backend/app/models/style.py`
```python
import uuid
from datetime import datetime
from sqlalchemy import Column, String, Text, Boolean, DateTime, ForeignKey
from app.database import Base


class StyleProfile(Base):
    __tablename__ = "style_profiles"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    rules_json = Column(Text, nullable=False, default="{}")
    is_default = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
```

- [ ] **Step 6: 创建数据库表**

```bash
cd backend && python -c "
from app.database import engine, Base
from app.models import Project, OutlineNode, Chapter, GenerationLog, StyleProfile
Base.metadata.create_all(bind=engine)
print('Tables created')
"
```

Expected: `Tables created`

- [ ] **Step 7: Commit**

```bash
git add backend/app/models/
git commit -m "feat: add SQLAlchemy models for project, outline, chapter, style"
```

### Task 2.2: Pydantic Schemas

- [ ] **Step 1: 创建 schemas/__init__.py**

文件: `backend/app/schemas/__init__.py`
```python
```

- [ ] **Step 2: 创建 schemas/project.py**

文件: `backend/app/schemas/project.py`
```python
from datetime import datetime
from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    genre: str = Field(default="")
    description: str = Field(default="")
    pen_name: str = Field(default="佚名")


class ProjectUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)
    genre: str | None = None
    description: str | None = None
    pen_name: str | None = None
    status: str | None = None


class ProjectOut(BaseModel):
    id: str
    name: str
    genre: str
    description: str
    pen_name: str
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ProjectListOut(BaseModel):
    id: str
    name: str
    genre: str
    status: str
    total_chapters: int = 0
    approved_chapters: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
```

- [ ] **Step 3: 创建 schemas/outline.py**

文件: `backend/app/schemas/outline.py`
```python
from datetime import datetime
from pydantic import BaseModel, Field


class OutlineNodeCreate(BaseModel):
    project_id: str
    parent_id: str | None = None
    level: str = Field(..., pattern="^(volume|chapter|section)$")
    title: str = Field(..., min_length=1, max_length=255)
    summary: str = Field(default="")
    target_word_count: int = Field(default=3000)
    notes: str = Field(default="")


class OutlineNodeUpdate(BaseModel):
    title: str | None = None
    summary: str | None = None
    target_word_count: int | None = None
    notes: str | None = None


class OutlineNodeOut(BaseModel):
    id: str
    project_id: str
    parent_id: str | None
    level: str
    title: str
    summary: str
    sort_order: int
    target_word_count: int
    notes: str
    chapter_status: str | None = None
    children: list["OutlineNodeOut"] = []

    class Config:
        from_attributes = True


class OutlineReorder(BaseModel):
    node_id: str
    new_parent_id: str | None = None
    new_sort_order: int


class OutlineSuggestRequest(BaseModel):
    description: str
    genre: str
    volume_count: int = Field(default=3)
    chapters_per_volume: int = Field(default=10)
```

- [ ] **Step 4: 创建 schemas/chapter.py**

文件: `backend/app/schemas/chapter.py`
```python
from datetime import datetime
from pydantic import BaseModel


class ChapterOut(BaseModel):
    id: str
    outline_node_id: str
    content: str
    actual_word_count: int
    status: str
    generation_version: int
    retry_count: int
    revision_notes: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ChapterReviewOut(BaseModel):
    chapter: ChapterOut
    title: str = ""
    target_word_count: int = 0
    word_count_diff: int = 0
    word_count_diff_pct: float = 0.0
    banned_findings: list = []
    ai_review_notes: str = ""


class ChapterContentUpdate(BaseModel):
    content: str


class GenerationLogOut(BaseModel):
    id: str
    chapter_id: str
    stage: str
    tokens_in: int
    tokens_out: int
    cost: float
    duration_ms: int
    status: str
    error_message: str = ""
    created_at: datetime

    class Config:
        from_attributes = True
```

- [ ] **Step 5: 创建 schemas/style.py**

文件: `backend/app/schemas/style.py`
```python
from datetime import datetime
from pydantic import BaseModel


class StyleProfileCreate(BaseModel):
    name: str
    rules_json: dict = {}
    is_default: bool = False


class StyleProfileUpdate(BaseModel):
    name: str | None = None
    rules_json: dict | None = None
    is_default: bool | None = None


class StyleProfileOut(BaseModel):
    id: str
    project_id: str
    name: str
    rules_json: str
    is_default: bool
    created_at: datetime

    class Config:
        from_attributes = True
```

- [ ] **Step 6: Commit**

```bash
git add backend/app/schemas/
git commit -m "feat: add Pydantic request/response schemas"
```

### Task 2.3: 资源文件

- [ ] **Step 1: 创建 banned_patterns.json**

文件: `backend/resources/banned_patterns.json`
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

- [ ] **Step 2: 创建 style_presets.json**

文件: `backend/resources/style_presets.json`
```json
[
  {
    "id": "fast_paced",
    "name": "爽文快节奏",
    "rules": {
      "tone": "第三人称，快节奏，杀伐果断，对话干脆",
      "banned_patterns": [],
      "banned_patterns_enabled": true,
      "dialogue_rules": "主角话少行动多，一句话不超过30字；反派话多自大突出反差；路人对话简短带情绪",
      "sentence_rules": "战斗/冲突场景短句连击（5-15字），日常过渡段落句子正常节奏。一段不超过4句话。偶尔一句话成段制造冲击力。",
      "custom_instructions": "爽点前置，一章至少一个打脸/突破/反转。描写从简，多用行动和对话代替心理描写。禁止大段景物和背景铺陈。"
    }
  },
  {
    "id": "classical",
    "name": "古风文雅",
    "rules": {
      "tone": "第三人称，文白夹杂，意境深远，留白克制",
      "banned_patterns": [],
      "banned_patterns_enabled": true,
      "dialogue_rules": "对话可适度文言化，长者言简意赅，青年角色口语化但不用现代词汇",
      "sentence_rules": "句子长短随心，偶用四六骈句，景色描写服务于氛围而非堆砌辞藻",
      "custom_instructions": "避免现代比喻和网络用语。战斗描写注重意境而非招式名。人物称呼保持古风（公子、道友、阁下）。"
    }
  },
  {
    "id": "urban_light",
    "name": "都市轻小说",
    "rules": {
      "tone": "第一或第三人称，轻松幽默，偶尔吐槽，节奏明快",
      "banned_patterns": [],
      "banned_patterns_enabled": true,
      "dialogue_rules": "对话自然口语化，允许适当网络用语。用对话推进剧情为主，旁白为辅。",
      "sentence_rules": "段落偏短，轻松段子类内容句子快节奏。日常描写可以碎一点，对话多的时候一段一句。",
      "custom_instructions": "适当使用内心独白和OS吐槽。幽默感靠角色反应和吐槽，不靠作者旁白强行搞笑。"
    }
  }
]
```

- [ ] **Step 3: Commit**

```bash
git add backend/resources/
git commit -m "feat: add banned patterns list and style presets"
```

---

## Phase 3: 后端核心服务

### Task 3.1: DeepSeek API 客户端

**File:** Create `backend/app/services/deepseek_client.py`

- [ ] **Step 1: 实现 DeepSeekClient**

```python
import time
import httpx
from app.config import settings


class DeepSeekClient:
    def __init__(self):
        self.api_key = settings.DEEPSEEK_API_KEY
        self.base_url = settings.DEEPSEEK_BASE_URL.rstrip("/")
        self.timeout = httpx.Timeout(120.0)

    def chat(self, system_prompt: str, user_message: str, temperature: float = 0.8) -> dict:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": "deepseek-chat",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            "temperature": temperature,
            "max_tokens": 4096,
        }

        start = time.time()
        last_error = None

        for attempt in range(4):
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.post(
                        f"{self.base_url}/chat/completions",
                        headers=headers,
                        json=payload,
                    )
                if resp.status_code == 429:
                    wait = 2 ** attempt
                    time.sleep(wait)
                    continue
                resp.raise_for_status()
                body = resp.json()
                return {
                    "content": body["choices"][0]["message"]["content"],
                    "tokens_in": body.get("usage", {}).get("prompt_tokens", 0),
                    "tokens_out": body.get("usage", {}).get("completion_tokens", 0),
                    "duration_ms": int((time.time() - start) * 1000),
                    "success": True,
                    "error": None,
                }
            except Exception as e:
                last_error = str(e)
                if attempt < 1:
                    time.sleep(1)
                    continue

        return {
            "content": "",
            "tokens_in": 0,
            "tokens_out": 0,
            "duration_ms": int((time.time() - start) * 1000),
            "success": False,
            "error": last_error,
        }


deepseek = DeepSeekClient()
```

- [ ] **Step 2: 验证导入**

```bash
cd backend && python -c "from app.services.deepseek_client import deepseek; print('OK')"
```

Expected: `OK`

- [ ] **Step 3: Commit**

```bash
git add backend/app/services/deepseek_client.py backend/app/services/__init__.py
git commit -m "feat: add DeepSeek API client with retry and timeout"
```

### Task 3.2: Banned Patterns 引擎

**File:** Create `backend/app/engines/banned_patterns.py`

- [ ] **Step 1: 实现 BannedPatternScanner**

```python
import json
import re
from pathlib import Path


class BannedPatternScanner:
    def __init__(self):
        self.patterns: list[tuple[str, str]] = []
        self._load_defaults()

    def _load_defaults(self):
        path = Path(__file__).parent.parent.parent / "resources" / "banned_patterns.json"
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            self.patterns = [(p[0], p[1]) for p in raw]

    def add_custom(self, patterns: list[tuple[str, str]]):
        self.patterns.extend(patterns)

    def scan(self, text: str) -> list[dict]:
        findings = []
        lines = text.split("\n")
        for i, line in enumerate(lines, start=1):
            for pattern, reason in self.patterns:
                if re.search(pattern, line):
                    findings.append({
                        "line": i,
                        "text": line.strip()[:80],
                        "pattern": pattern,
                        "reason": reason,
                    })
        return findings


scanner = BannedPatternScanner()
```

- [ ] **Step 2: 验证**

```bash
cd backend && python -c "
from app.engines.banned_patterns import scanner
findings = scanner.scan('在这个奇幻的世界里，然而他并不知道危险将近。')
print('Findings:', len(findings))
for f in findings:
    print(f'  L{f[\"line\"]}: {f[\"reason\"]} — \"{f[\"text\"]}\"')
"
```

Expected: 至少检测到 "在这个奇幻的世界" 和 "然而他并不知道"

- [ ] **Step 3: Commit**

```bash
git add backend/app/engines/
git commit -m "feat: add banned patterns scanner engine"
```

### Task 3.3: Style Engine

**File:** Create `backend/app/engines/style_engine.py`

- [ ] **Step 1: 实现 StyleEngine**

```python
import json
from pathlib import Path
from app.models.style import StyleProfile


class StyleEngine:

    WRITING_RULES = """你是资深网络小说作家，笔名「{pen_name}」。你精通{genre}类网文的写作。

写作铁律：
1. 直接进剧情，禁止"在这个世界中""随着XX的发展""众所周知"等开篇套话
2. 对话要有角色个性，不同角色用词习惯不同，禁止全员书面语
3. 句子长短交错，禁止连续3句以上结构相同的句子
4. 段落2-4句为主，偶尔一句话成段制造张力
5. 禁止"总而言之""综上所述""此外""与此同时"等作文连接词
6. 爽点直接给，不要铺垫三句话才到正题
7. 用具体动作和对话推进剧情，不要用旁白概括"""

    STYLE_REVIEW_PROMPT = """你是一位严格的网文编辑。审查以下文本，只指出以下3类问题（直接列出行号和原文，总共不超过200字）：
1. 连续3句以上结构相同的句子
2. 角色对话风格雷同（多个角色说话像一个调）
3. 明显的AI套话痕迹（"在这个世界中""然而XX并不知道""与此同时""总而言之""不禁XX起来"等）

不需要总结，直接列出问题。如果没有发现问题就说"未发现问题"。
注意：你的任务是找出问题，而不是评价写作好坏。"""

    @staticmethod
    def load_presets() -> list[dict]:
        path = Path(__file__).parent.parent.parent / "resources" / "style_presets.json"
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        return []

    @staticmethod
    def build_writing_instructions(profile: StyleProfile | None, genre: str, pen_name: str) -> str:
        base = StyleEngine.WRITING_RULES.format(pen_name=pen_name, genre=genre)
        if profile and profile.rules_json:
            try:
                rules = json.loads(profile.rules_json)
            except (json.JSONDecodeError, TypeError):
                rules = profile.rules_json if isinstance(profile.rules_json, dict) else {}
            extras = []
            if rules.get("tone"):
                extras.append(f"文风基调：{rules['tone']}")
            if rules.get("dialogue_rules"):
                extras.append(f"对话规则：{rules['dialogue_rules']}")
            if rules.get("sentence_rules"):
                extras.append(f"句式规则：{rules['sentence_rules']}")
            if rules.get("custom_instructions"):
                extras.append(f"额外要求：{rules['custom_instructions']}")
            if extras:
                base += "\n\n风格专项要求：\n" + "\n".join(extras)
            if rules.get("banned_patterns_enabled") and rules.get("banned_patterns"):
                bp_list = rules["banned_patterns"]
                base += f"\n\n绝对禁止使用以下词语或句式：{', '.join(bp_list)}"
        return base

    @staticmethod
    def get_banned_patterns_enabled(profile: StyleProfile | None) -> bool:
        if not profile or not profile.rules_json:
            return True
        try:
            rules = json.loads(profile.rules_json)
        except (json.JSONDecodeError, TypeError):
            return True
        return rules.get("banned_patterns_enabled", True)

    @staticmethod
    def get_custom_banned_patterns(profile: StyleProfile | None) -> list[tuple[str, str]]:
        if not profile or not profile.rules_json:
            return []
        try:
            rules = json.loads(profile.rules_json)
        except (json.JSONDecodeError, TypeError):
            return []
        patterns = rules.get("banned_patterns", [])
        if isinstance(patterns, list):
            return [(p, "自定义禁用词") if isinstance(p, str) else (p[0], p[1]) for p in patterns]
        return []
```

- [ ] **Step 2: Commit**

```bash
git add backend/app/engines/style_engine.py
git commit -m "feat: add style engine with writing rules and review prompts"
```

### Task 3.4: 上下文组装器（Harness Stage 1）

**File:** Create `backend/app/services/context_builder.py`

- [ ] **Step 1: 实现 ContextBuilder**

```python
import json
from sqlalchemy.orm import Session
from app.models.outline import OutlineNode
from app.models.style import StyleProfile
from app.engines.style_engine import StyleEngine


class ContextBuilder:
    def __init__(self, db: Session):
        self.db = db

    def build(self, chapter_node: OutlineNode) -> tuple[str, str]:
        project = chapter_node.project_id
        project_obj = self.db.query(
            __import__("app.models.project", fromlist=["Project"]).Project
        ).filter_by(id=project).first()

        volume = self.db.query(OutlineNode).filter_by(id=chapter_node.parent_id).first()

        sections = (
            self.db.query(OutlineNode)
            .filter_by(parent_id=chapter_node.id, level="section")
            .order_by(OutlineNode.sort_order)
            .all()
        )

        style_profile = (
            self.db.query(StyleProfile)
            .filter_by(project_id=project, is_default=True)
            .first()
        )

        recent_summaries = self._get_recent_summaries(chapter_node)

        style_instructions = StyleEngine.build_writing_instructions(
            style_profile,
            project_obj.genre if project_obj else "",
            project_obj.pen_name if project_obj else "佚名",
        )

        section_list = []
        total_words = 0
        for sec in sections:
            section_list.append(
                f"· {sec.title}：{sec.summary}（目标 ~{sec.target_word_count} 字）"
            )
            total_words += sec.target_word_count

        system_prompt = f"""{style_instructions}

本次写作任务：
- 卷：{volume.title if volume else '无'}
- 章：{chapter_node.title}（{chapter_node.summary}）
- 本章分为 {len(sections)} 节，每节要点如下：
{chr(10).join(section_list)}
- 前情提要（近3章概要）：{recent_summaries if recent_summaries else '（此为最前章节，无前情提要）'}

重要：严格按照每节要点来写，在每节开头用「## {sections[0].title if sections else '第一节'}」格式标注节标题。总字数目标：{total_words} 字。每节字数分别控制在各自目标 ±20%。"""

        user_message = f"请开始创作《{project_obj.name if project_obj else ''}》第{self._get_chapter_number(chapter_node)}章：{chapter_node.title}。直接输出正文，不要任何开场白或结束语。"

        return system_prompt, user_message

    def _get_recent_summaries(self, chapter_node: OutlineNode, count: int = 3) -> str:
        same_level = (
            self.db.query(OutlineNode)
            .filter(
                OutlineNode.parent_id == chapter_node.parent_id,
                OutlineNode.sort_order < chapter_node.sort_order,
            )
            .order_by(OutlineNode.sort_order.desc())
            .limit(count)
            .all()
        )
        summaries = [f"第{n.sort_order+1}章 {n.title}：{n.summary}" for n in reversed(same_level)]
        return "\n".join(summaries) if summaries else ""

    def _get_chapter_number(self, node: OutlineNode) -> int:
        count = (
            self.db.query(OutlineNode)
            .filter(
                OutlineNode.parent_id == node.parent_id,
                OutlineNode.sort_order <= node.sort_order,
            )
            .count()
        )
        return count
```

- [ ] **Step 2: Commit**

```bash
git add backend/app/services/context_builder.py
git commit -m "feat: add context assembler (harness stage 1)"
```

### Task 3.5: 草稿生成器（Harness Stage 2）

**File:** Create `backend/app/services/draft_generator.py`

- [ ] **Step 1: 实现 DraftGenerator**

```python
import time
from sqlalchemy.orm import Session
from app.models.chapter import Chapter, GenerationLog
from app.models.outline import OutlineNode
from app.services.deepseek_client import deepseek


class DraftGenerator:
    def __init__(self, db: Session):
        self.db = db

    def generate(self, chapter: Chapter, system_prompt: str, user_message: str) -> dict:
        chapter.status = "drafting"
        self.db.commit()

        result = deepseek.chat(system_prompt, user_message, temperature=0.8)

        log = GenerationLog(
            chapter_id=chapter.id,
            stage="draft_generate",
            prompt_snapshot=f"system:\n{system_prompt}\n\nuser:\n{user_message}",
            completion_text=result["content"],
            tokens_in=result["tokens_in"],
            tokens_out=result["tokens_out"],
            cost=self._estimate_cost(result["tokens_in"], result["tokens_out"]),
            duration_ms=result["duration_ms"],
            status="success" if result["success"] else "error",
            error_message=result.get("error") or "",
        )
        self.db.add(log)

        if result["success"]:
            chapter.content = result["content"]
            chapter.actual_word_count = self._count_chinese_chars(result["content"])
            chapter.generation_version += 1
        else:
            chapter.status = "planned"

        self.db.commit()
        return {"success": result["success"], "error": result.get("error")}

    @staticmethod
    def _count_chinese_chars(text: str) -> int:
        import re
        return len(re.findall(r"[一-鿿]", text))

    @staticmethod
    def _estimate_cost(tokens_in: int, tokens_out: int) -> float:
        price_in = 1.0 / 1_000_000
        price_out = 2.0 / 1_000_000
        return (tokens_in * price_in + tokens_out * price_out)
```

- [ ] **Step 2: Commit**

```bash
git add backend/app/services/draft_generator.py
git commit -m "feat: add draft generator (harness stage 2)"
```

### Task 3.6: 风格审查器（Harness Stage 3）

**File:** Create `backend/app/services/style_reviewer.py`

- [ ] **Step 1: 实现 StyleReviewer**

```python
import json
from sqlalchemy.orm import Session
from app.models.chapter import GenerationLog
from app.models.style import StyleProfile
from app.engines.banned_patterns import scanner
from app.engines.style_engine import StyleEngine
from app.services.deepseek_client import deepseek


class StyleReviewer:
    def __init__(self, db: Session):
        self.db = db

    def review(self, chapter_content: str, project_id: str) -> dict:
        profile = (
            self.db.query(StyleProfile)
            .filter_by(project_id=project_id, is_default=True)
            .first()
        )

        banned_findings = []
        if StyleEngine.get_banned_patterns_enabled(profile):
            custom = StyleEngine.get_custom_banned_patterns(profile)
            if custom:
                scanner.add_custom(custom)
            banned_findings = scanner.scan(chapter_content)

        ai_review = ""
        if chapter_content.strip():
            result = deepseek.chat(
                StyleEngine.STYLE_REVIEW_PROMPT,
                f"审查以下章节正文：\n\n{chapter_content[:3000]}",
                temperature=0.3,
            )
            ai_review = result["content"] if result["success"] else "AI审查调用失败"

        review_report = json.dumps({
            "banned_findings": banned_findings,
            "ai_review": ai_review,
        }, ensure_ascii=False)

        return {
            "banned_findings": banned_findings,
            "ai_review": ai_review,
            "is_clean": len(banned_findings) == 0 and ("未发现问题" in ai_review),
        }

    def attach_report_to_chapter(self, chapter, report: dict):
        chapter.revision_notes = json.dumps({
            "banned_findings": report["banned_findings"],
            "ai_review": report["ai_review"],
        }, ensure_ascii=False)

        log = GenerationLog(
            chapter_id=chapter.id,
            stage="style_review",
            prompt_snapshot=StyleEngine.STYLE_REVIEW_PROMPT,
            completion_text=report["ai_review"],
            tokens_in=0,
            tokens_out=0,
            cost=0.0,
            duration_ms=0,
            status="success",
        )
        self.db.add(log)
        self.db.commit()
```

- [ ] **Step 2: Commit**

```bash
git add backend/app/services/style_reviewer.py
git commit -m "feat: add style reviewer (harness stage 3)"
```

### Task 3.7: 字数校验器（Harness Stage 4）

**File:** Create `backend/app/services/word_counter.py`

- [ ] **Step 1: 实现 WordCounter**

```python
import re
from app.models.chapter import GenerationLog
from app.services.deepseek_client import deepseek


class WordCounter:

    @staticmethod
    def count(text: str) -> int:
        return len(re.findall(r"[一-鿿]", text))

    @staticmethod
    def check(actual: int, target: int) -> dict:
        if target <= 0:
            return {"ok": True, "diff": 0, "diff_pct": 0.0}
        diff = actual - target
        diff_pct = round((diff / target) * 100, 1)
        return {
            "ok": -20 <= diff_pct <= 20,
            "diff": diff,
            "diff_pct": diff_pct,
        }

    @staticmethod
    def adjust(chapter, target_words: int, db) -> dict:
        current = WordCounter.count(chapter.content)
        diff = current - target_words
        if abs(diff) / max(target_words, 1) <= 0.20:
            return {"adjusted": False, "content": chapter.content, "actual": current}

        if diff < 0:
            system_prompt = "你是一位网文作者。在保持原有风格和剧情的基础上，为以下章节扩展内容。增加细节描写、对话、内心活动。不要改变剧情走向，只扩展丰富度。直接输出修改后的完整章节。"
        else:
            system_prompt = "你是一位网文编辑。在保持原有风格和剧情的基础上，精简以下章节。删除冗余描写、重复表述，保留核心剧情和精彩段落。直接输出精简后的完整章节。"

        user_msg = f"目标字数：{target_words}字。当前字数：{current}字。\n\n原文：\n{chapter.content}"

        result = deepseek.chat(system_prompt, user_msg, temperature=0.5)
        new_content = result["content"] if result["success"] else chapter.content
        new_count = WordCounter.count(new_content)

        log = GenerationLog(
            chapter_id=chapter.id,
            stage="word_count_check",
            prompt_snapshot=system_prompt,
            completion_text=new_content if result["success"] else "",
            tokens_in=result["tokens_in"],
            tokens_out=result["tokens_out"],
            cost=0.0,
            duration_ms=result["duration_ms"],
            status="success" if result["success"] else "error",
            error_message=result.get("error") or "",
        )
        db.add(log)

        if result["success"]:
            chapter.content = new_content
            chapter.actual_word_count = new_count
            db.commit()
            return {"adjusted": True, "content": new_content, "actual": new_count}

        return {"adjusted": False, "content": chapter.content, "actual": current, "error": result.get("error")}
```

- [ ] **Step 2: Commit**

```bash
git add backend/app/services/word_counter.py
git commit -m "feat: add word counter and adjuster (harness stage 4)"
```

### Task 3.8: Harness 编排器

**File:** Create `backend/app/services/harness.py`

- [ ] **Step 1: 实现 Harness（流水线主控）**

```python
import json
from sqlalchemy.orm import Session
from app.models.outline import OutlineNode
from app.models.chapter import Chapter, GenerationLog
from app.models.project import Project
from app.services.context_builder import ContextBuilder
from app.services.draft_generator import DraftGenerator
from app.services.style_reviewer import StyleReviewer
from app.services.word_counter import WordCounter


class Harness:
    def __init__(self, db: Session):
        self.db = db

    def run(self, outline_node_id: str) -> dict:
        chapter_node = self.db.query(OutlineNode).filter_by(id=outline_node_id).first()
        if not chapter_node or chapter_node.level != "chapter":
            return {"success": False, "error": "节点不存在或不是章节级节点"}

        chapter = self.db.query(Chapter).filter_by(outline_node_id=outline_node_id).first()
        if not chapter:
            chapter = Chapter(outline_node_id=outline_node_id)
            self.db.add(chapter)
            self.db.commit()

        try:
            # Stage 1: Context
            ctx_builder = ContextBuilder(self.db)
            system_prompt, user_message = ctx_builder.build(chapter_node)

            # Stage 2: Draft
            draft_gen = DraftGenerator(self.db)
            draft_result = draft_gen.generate(chapter, system_prompt, user_message)
            if not draft_result["success"]:
                return {"success": False, "error": f"草稿生成失败: {draft_result['error']}", "stage": "draft_generate"}

            # Stage 3: Style Review
            reviewer = StyleReviewer(self.db)
            review_report = reviewer.review(chapter.content, chapter_node.project_id)
            reviewer.attach_report_to_chapter(chapter, review_report)

            # Stage 4: Word Count
            target_words = sum(
                n.target_word_count for n in
                self.db.query(OutlineNode).filter_by(parent_id=outline_node_id, level="section").all()
            )
            wc = WordCounter()
            check = wc.check(chapter.actual_word_count, target_words)

            if not check["ok"]:
                wc.adjust(chapter, target_words, self.db)
                chapter.actual_word_count = WordCounter.count(chapter.content)

            # Update revision notes with word count info
            notes = {}
            if chapter.revision_notes:
                try:
                    notes = json.loads(chapter.revision_notes)
                except json.JSONDecodeError:
                    pass
            notes["word_count"] = {
                "actual": chapter.actual_word_count,
                "target": target_words,
                "diff": chapter.actual_word_count - target_words,
            }
            chapter.revision_notes = json.dumps(notes, ensure_ascii=False)

            # Stage 5: Submit for review (or auto-approve if batch mode)
            project = self.db.query(Project).filter_by(id=chapter_node.project_id).first()
            if self._should_auto_approve(project):
                chapter.status = "approved"
                self.db.commit()
                return {"success": True, "chapter_id": chapter.id, "auto_approved": True}
            else:
                chapter.status = "in_review"
                self.db.commit()
                return {"success": True, "chapter_id": chapter.id, "status": "in_review"}

        except Exception as e:
            self.db.rollback()
            return {"success": False, "error": str(e)}

    def _should_auto_approve(self, project: Project) -> bool:
        if not project:
            return False
        # Check consecutive approved chapters
        chapters = (
            self.db.query(Chapter)
            .join(OutlineNode, Chapter.outline_node_id == OutlineNode.id)
            .filter(OutlineNode.project_id == project.id)
            .order_by(Chapter.updated_at.desc())
            .limit(5)
            .all()
        )
        if len(chapters) < 3:
            return False
        for ch in chapters[:3]:
            if ch.status != "approved":
                return False
        return True
```

- [ ] **Step 2: Commit**

```bash
git add backend/app/services/harness.py backend/app/services/__init__.py
git commit -m "feat: add harness orchestrator (full 5-stage pipeline)"
```

---

## Phase 4: API 路由

### Task 4.1: 项目管理路由

**File:** Create `backend/app/routers/projects.py`

- [ ] **Step 1: 实现 projects router**

```python
import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.project import Project
from app.models.outline import OutlineNode
from app.models.chapter import Chapter
from app.schemas.project import ProjectCreate, ProjectUpdate, ProjectOut, ProjectListOut

router = APIRouter(tags=["projects"])


@router.get("/projects", response_model=list[ProjectListOut])
def list_projects(db: Session = Depends(get_db)):
    projects = db.query(Project).order_by(Project.updated_at.desc()).all()
    result = []
    for p in projects:
        total = db.query(OutlineNode).filter_by(project_id=p.id, level="chapter").count()
        approved = (
            db.query(Chapter)
            .join(OutlineNode, Chapter.outline_node_id == OutlineNode.id)
            .filter(OutlineNode.project_id == p.id, Chapter.status == "approved")
            .count()
        )
        result.append(ProjectListOut(
            id=p.id, name=p.name, genre=p.genre, status=p.status,
            total_chapters=total, approved_chapters=approved,
            created_at=p.created_at, updated_at=p.updated_at,
        ))
    return result


@router.post("/projects", response_model=ProjectOut, status_code=201)
def create_project(data: ProjectCreate, db: Session = Depends(get_db)):
    project = Project(**data.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("/projects/{project_id}", response_model=ProjectOut)
def get_project(project_id: str, db: Session = Depends(get_db)):
    project = db.query(Project).filter_by(id=project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    return project


@router.put("/projects/{project_id}", response_model=ProjectOut)
def update_project(project_id: str, data: ProjectUpdate, db: Session = Depends(get_db)):
    project = db.query(Project).filter_by(id=project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    for key, val in data.model_dump(exclude_none=True).items():
        setattr(project, key, val)
    db.commit()
    db.refresh(project)
    return project


@router.delete("/projects/{project_id}")
def delete_project(project_id: str, db: Session = Depends(get_db)):
    project = db.query(Project).filter_by(id=project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    db.delete(project)
    db.commit()
    return {"ok": True}


@router.get("/projects/{project_id}/settings")
def get_project_settings(project_id: str, db: Session = Depends(get_db)):
    project = db.query(Project).filter_by(id=project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    return {"pen_name": project.pen_name, "batch_threshold": 3}


@router.put("/projects/{project_id}/settings")
def update_project_settings(project_id: str, data: dict, db: Session = Depends(get_db)):
    project = db.query(Project).filter_by(id=project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    if "pen_name" in data:
        project.pen_name = data["pen_name"]
    db.commit()
    return {"ok": True}
```

- [ ] **Step 2: Commit**

```bash
git add backend/app/routers/projects.py backend/app/routers/__init__.py
git commit -m "feat: add projects REST API"
```

### Task 4.2: 大纲管理路由

**File:** Create `backend/app/routers/outlines.py`

- [ ] **Step 1: 实现 outlines router**

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.outline import OutlineNode
from app.models.chapter import Chapter
from app.schemas.outline import (
    OutlineNodeCreate, OutlineNodeUpdate, OutlineNodeOut,
    OutlineReorder, OutlineSuggestRequest,
)
from app.services.deepseek_client import deepseek

router = APIRouter(tags=["outlines"])


def build_tree(nodes: list[OutlineNode], parent_id: str | None = None, chapters: dict = {}) -> list[dict]:
    result = []
    children = [n for n in nodes if n.parent_id == parent_id]
    children.sort(key=lambda x: x.sort_order)
    for node in children:
        item = {
            "id": node.id, "project_id": node.project_id, "parent_id": node.parent_id,
            "level": node.level, "title": node.title, "summary": node.summary,
            "sort_order": node.sort_order, "target_word_count": node.target_word_count,
            "notes": node.notes, "chapter_status": chapters.get(node.id),
            "children": build_tree(nodes, node.id, chapters),
        }
        result.append(item)
    return result


@router.get("/projects/{project_id}/outline")
def get_outline(project_id: str, db: Session = Depends(get_db)):
    nodes = db.query(OutlineNode).filter_by(project_id=project_id).all()
    chapter_nodes = [n for n in nodes if n.level == "chapter"]
    chapter_ids = [n.id for n in chapter_nodes]
    chapter_statuses = {}
    if chapter_ids:
        chapters = (
            db.query(Chapter)
            .filter(Chapter.outline_node_id.in_(chapter_ids))
            .all()
        )
        chapter_statuses = {ch.outline_node_id: ch.status for ch in chapters}
    return build_tree(nodes, parent_id=None, chapters=chapter_statuses)


@router.post("/projects/{project_id}/outline", response_model=OutlineNodeOut, status_code=201)
def add_outline_node(project_id: str, data: OutlineNodeCreate, db: Session = Depends(get_db)):
    max_order = (
        db.query(OutlineNode)
        .filter_by(project_id=project_id, parent_id=data.parent_id)
        .count()
    )
    node = OutlineNode(
        project_id=project_id,
        parent_id=data.parent_id,
        level=data.level,
        title=data.title,
        summary=data.summary,
        sort_order=max_order,
        target_word_count=data.target_word_count,
        notes=data.notes,
    )
    db.add(node)
    db.commit()
    db.refresh(node)
    return node


@router.put("/outline/{node_id}", response_model=OutlineNodeOut)
def update_outline_node(node_id: str, data: OutlineNodeUpdate, db: Session = Depends(get_db)):
    node = db.query(OutlineNode).filter_by(id=node_id).first()
    if not node:
        raise HTTPException(status_code=404, detail="节点不存在")
    for key, val in data.model_dump(exclude_none=True).items():
        setattr(node, key, val)
    db.commit()
    db.refresh(node)
    return node


@router.delete("/outline/{node_id}")
def delete_outline_node(node_id: str, db: Session = Depends(get_db)):
    node = db.query(OutlineNode).filter_by(id=node_id).first()
    if not node:
        raise HTTPException(status_code=404, detail="节点不存在")

    def collect_ids(n):
        ids = [n.id]
        for child in db.query(OutlineNode).filter_by(parent_id=n.id).all():
            ids.extend(collect_ids(child))
        return ids

    all_ids = collect_ids(node)
    db.query(Chapter).filter(Chapter.outline_node_id.in_(all_ids)).delete(synchronize_session=False)
    db.query(OutlineNode).filter(OutlineNode.id.in_(all_ids)).delete(synchronize_session=False)
    db.commit()
    return {"ok": True}


@router.put("/outline/reorder")
def reorder_outline(data: OutlineReorder, db: Session = Depends(get_db)):
    node = db.query(OutlineNode).filter_by(id=data.node_id).first()
    if not node:
        raise HTTPException(status_code=404, detail="节点不存在")
    node.sort_order = data.new_sort_order
    node.parent_id = data.new_parent_id
    db.commit()
    return {"ok": True}


@router.post("/projects/{project_id}/outline/suggest")
def suggest_outline(project_id: str, data: OutlineSuggestRequest, db: Session = Depends(get_db)):
    prompt = f"""你是一位资深的网络小说大纲策划人。请为以下小说构思一个完整的三层大纲（卷 → 章 → 节）。

小说设定：
- 书名：小说
- 题材：{data.genre}
- 故事核心：{data.description}

要求：
1. 生成 {data.volume_count} 卷，每卷 {data.chapters_per_volume} 章，每章 2-3 节
2. 每节需有 1-2 句话的内容摘要
3. 用 JSON 格式输出，结构如下：
```json
[
  {{
    "level": "volume",
    "title": "第一卷标题",
    "summary": "本卷简介",
    "children": [
      {{
        "level": "chapter",
        "title": "第一章标题",
        "summary": "本章简介",
        "children": [
          {{ "level": "section", "title": "第1节标题", "summary": "本节内容摘要", "target_word_count": 1000 }},
          {{ "level": "section", "title": "第2节标题", "summary": "本节内容摘要", "target_word_count": 1000 }}
        ]
      }}
    ]
  }}
]
```

只输出 JSON，不要任何解释文字。"""

    result = deepseek.chat(prompt, "请生成大纲 JSON", temperature=0.7)
    return {
        "suggestion": result["content"],
        "success": result["success"],
        "error": result.get("error"),
    }
```

- [ ] **Step 2: Commit**

```bash
git add backend/app/routers/outlines.py
git commit -m "feat: add outlines REST API with AI suggestion endpoint"
```

### Task 4.3: 章节管理路由

**File:** Create `backend/app/routers/chapters.py`

- [ ] **Step 1: 实现 chapters router**

```python
import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.outline import OutlineNode
from app.models.chapter import Chapter, GenerationLog
from app.schemas.chapter import ChapterOut, ChapterReviewOut, ChapterContentUpdate, GenerationLogOut
from app.services.harness import Harness

router = APIRouter(tags=["chapters"])


@router.post("/chapters/generate/{outline_node_id}")
def generate_chapter(outline_node_id: str, db: Session = Depends(get_db)):
    harness = Harness(db)
    result = harness.run(outline_node_id)
    if result["success"]:
        return result
    raise HTTPException(status_code=500, detail=result.get("error", "生成失败"))


@router.get("/chapters/{chapter_id}")
def get_chapter(chapter_id: str, db: Session = Depends(get_db)):
    chapter = db.query(Chapter).filter_by(id=chapter_id).first()
    if not chapter:
        raise HTTPException(status_code=404, detail="章节不存在")

    outline_node = db.query(OutlineNode).filter_by(id=chapter.outline_node_id).first()
    target_words = 3000
    title = ""
    if outline_node:
        title = outline_node.title
        sections = db.query(OutlineNode).filter_by(parent_id=outline_node.id, level="section").all()
        target_words = sum(s.target_word_count for s in sections)

    revision_notes = {}
    if chapter.revision_notes:
        try:
            revision_notes = json.loads(chapter.revision_notes)
        except json.JSONDecodeError:
            pass

    return ChapterReviewOut(
        chapter=ChapterOut.model_validate(chapter),
        title=title,
        target_word_count=target_words,
        word_count_diff=chapter.actual_word_count - target_words,
        word_count_diff_pct=round((chapter.actual_word_count - target_words) / max(target_words, 1) * 100, 1),
        banned_findings=revision_notes.get("banned_findings", []),
        ai_review_notes=revision_notes.get("ai_review", ""),
    )


@router.post("/chapters/{chapter_id}/approve")
def approve_chapter(chapter_id: str, db: Session = Depends(get_db)):
    chapter = db.query(Chapter).filter_by(id=chapter_id).first()
    if not chapter:
        raise HTTPException(status_code=404, detail="章节不存在")
    chapter.status = "approved"
    db.commit()
    return {"ok": True}


@router.post("/chapters/{chapter_id}/reject")
def reject_chapter(chapter_id: str, db: Session = Depends(get_db)):
    chapter = db.query(Chapter).filter_by(id=chapter_id).first()
    if not chapter:
        raise HTTPException(status_code=404, detail="章节不存在")
    chapter.status = "rejected"
    chapter.retry_count += 1
    db.commit()
    return {"ok": True}


@router.put("/chapters/{chapter_id}/content")
def update_chapter_content(chapter_id: str, data: ChapterContentUpdate, db: Session = Depends(get_db)):
    chapter = db.query(Chapter).filter_by(id=chapter_id).first()
    if not chapter:
        raise HTTPException(status_code=404, detail="章节不存在")
    import re
    chapter.content = data.content
    chapter.actual_word_count = len(re.findall(r"[一-鿿]", data.content))
    db.commit()
    return {"ok": True, "actual_word_count": chapter.actual_word_count}


@router.get("/chapters/{chapter_id}/logs", response_model=list[GenerationLogOut])
def get_chapter_logs(chapter_id: str, db: Session = Depends(get_db)):
    logs = (
        db.query(GenerationLog)
        .filter_by(chapter_id=chapter_id)
        .order_by(GenerationLog.created_at.asc())
        .all()
    )
    return logs
```

- [ ] **Step 2: Commit**

```bash
git add backend/app/routers/chapters.py
git commit -m "feat: add chapters REST API with generate/approve/reject/edit"
```

### Task 4.4: 风格管理路由

**File:** Create `backend/app/routers/styles.py`

- [ ] **Step 1: 实现 styles router**

```python
import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.style import StyleProfile
from app.schemas.style import StyleProfileCreate, StyleProfileUpdate, StyleProfileOut
from app.engines.style_engine import StyleEngine

router = APIRouter(tags=["styles"])


@router.get("/projects/{project_id}/styles", response_model=list[StyleProfileOut])
def list_styles(project_id: str, db: Session = Depends(get_db)):
    return db.query(StyleProfile).filter_by(project_id=project_id).all()


@router.post("/projects/{project_id}/styles", response_model=StyleProfileOut, status_code=201)
def create_style(project_id: str, data: StyleProfileCreate, db: Session = Depends(get_db)):
    if data.is_default:
        db.query(StyleProfile).filter_by(project_id=project_id, is_default=True).update(
            {"is_default": False}
        )
    profile = StyleProfile(
        project_id=project_id,
        name=data.name,
        rules_json=json.dumps(data.rules_json, ensure_ascii=False),
        is_default=data.is_default,
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


@router.put("/styles/{style_id}", response_model=StyleProfileOut)
def update_style(style_id: str, data: StyleProfileUpdate, db: Session = Depends(get_db)):
    profile = db.query(StyleProfile).filter_by(id=style_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="风格配置不存在")
    if data.is_default:
        db.query(StyleProfile).filter_by(
            project_id=profile.project_id, is_default=True
        ).update({"is_default": False})
    for key, val in data.model_dump(exclude_none=True).items():
        if key == "rules_json" and val is not None:
            setattr(profile, key, json.dumps(val, ensure_ascii=False))
        else:
            setattr(profile, key, val)
    db.commit()
    db.refresh(profile)
    return profile


@router.get("/styles/presets")
def get_style_presets():
    return StyleEngine.load_presets()
```

- [ ] **Step 2: Commit**

```bash
git add backend/app/routers/styles.py
git commit -m "feat: add styles REST API with presets"
```

### Task 4.5: 导出路由

**File:** Create `backend/app/routers/export.py`

- [ ] **Step 1: 实现 export router**

```python
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.outline import OutlineNode
from app.models.chapter import Chapter

router = APIRouter(tags=["export"])


@router.get("/projects/{project_id}/export")
def export_project(project_id: str, format: str = "txt", db: Session = Depends(get_db)):
    nodes = db.query(OutlineNode).filter_by(project_id=project_id).all()
    volumes = sorted(
        [n for n in nodes if n.level == "volume"],
        key=lambda x: x.sort_order,
    )

    output_parts = []
    for vol in volumes:
        output_parts.append(f"\n{'='*60}")
        output_parts.append(f"  {vol.title}")
        output_parts.append(f"{'='*60}\n")
        output_parts.append(f"{vol.summary}\n")

        chapters = sorted(
            [n for n in nodes if n.parent_id == vol.id and n.level == "chapter"],
            key=lambda x: x.sort_order,
        )
        for ch in chapters:
            chapter = db.query(Chapter).filter_by(outline_node_id=ch.id).first()
            output_parts.append(f"\n{'─'*40}")
            output_parts.append(f"  {ch.title}")
            output_parts.append(f"{'─'*40}\n")

            if chapter and chapter.content:
                output_parts.append(chapter.content)
                output_parts.append("")
            else:
                output_parts.append("（尚未生成）\n")

    content = "\n".join(output_parts)

    if format == "md":
        return PlainTextResponse(content=content, media_type="text/markdown")
    return PlainTextResponse(content=content, media_type="text/plain")
```

- [ ] **Step 2: Commit**

```bash
git add backend/app/routers/export.py
git commit -m "feat: add export endpoint (TXT/Markdown)"
```

---

## Phase 5: 前端页面

### Task 5.1: API 请求层

**File:** Create `frontend/src/api/index.js`

- [ ] **Step 1: 实现 API 封装**

文件: `frontend/src/api/index.js`
```javascript
import axios from 'axios'

const api = axios.create({ baseURL: '/api/v1' })

export const projectAPI = {
  list: () => api.get('/projects'),
  create: (data) => api.post('/projects', data),
  get: (id) => api.get(`/projects/${id}`),
  update: (id, data) => api.put(`/projects/${id}`, data),
  delete: (id) => api.delete(`/projects/${id}`),
  getSettings: (id) => api.get(`/projects/${id}/settings`),
  updateSettings: (id, data) => api.put(`/projects/${id}/settings`, data),
  exportProject: (id, fmt = 'txt') => api.get(`/projects/${id}/export`, { params: { format: fmt }, responseType: 'text' }),
}

export const outlineAPI = {
  getTree: (projectId) => api.get(`/projects/${projectId}/outline`),
  addNode: (projectId, data) => api.post(`/projects/${projectId}/outline`, data),
  updateNode: (nodeId, data) => api.put(`/outline/${nodeId}`, data),
  deleteNode: (nodeId) => api.delete(`/outline/${nodeId}`),
  reorder: (data) => api.put('/outline/reorder', data),
  suggest: (projectId, data) => api.post(`/projects/${projectId}/outline/suggest`, data),
}

export const chapterAPI = {
  generate: (outlineNodeId) => api.post(`/chapters/generate/${outlineNodeId}`),
  get: (chapterId) => api.get(`/chapters/${chapterId}`),
  approve: (chapterId) => api.post(`/chapters/${chapterId}/approve`),
  reject: (chapterId) => api.post(`/chapters/${chapterId}/reject`),
  updateContent: (chapterId, data) => api.put(`/chapters/${chapterId}/content`, data),
  getLogs: (chapterId) => api.get(`/chapters/${chapterId}/logs`),
}

export const styleAPI = {
  list: (projectId) => api.get(`/projects/${projectId}/styles`),
  create: (projectId, data) => api.post(`/projects/${projectId}/styles`, data),
  update: (styleId, data) => api.put(`/styles/${styleId}`, data),
  getPresets: () => api.get('/styles/presets'),
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/api/
git commit -m "feat: add frontend API layer with axios"
```

### Task 5.2: Pinia 状态管理

- [ ] **Step 1: 创建 stores/project.js**

文件: `frontend/src/stores/project.js`
```javascript
import { defineStore } from 'pinia'
import { projectAPI } from '../api'

export const useProjectStore = defineStore('project', {
  state: () => ({
    projects: [],
    currentOutline: [],
    loading: false,
  }),
  actions: {
    async fetchProjects() {
      this.loading = true
      try {
        const { data } = await projectAPI.list()
        this.projects = data
      } finally {
        this.loading = false
      }
    },
    async createProject(form) {
      const { data } = await projectAPI.create(form)
      this.projects.unshift(data)
      return data
    },
    async deleteProject(id) {
      await projectAPI.delete(id)
      this.projects = this.projects.filter(p => p.id !== id)
    },
  },
})
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/stores/
git commit -m "feat: add Pinia project store"
```

### Task 5.3: 项目看板（Dashboard）

**File:** Create `frontend/src/views/Dashboard.vue`

- [ ] **Step 1: 实现 Dashboard.vue**

```vue
<template>
  <div class="dashboard">
    <el-header class="header">
      <h1>我的作品</h1>
      <el-button type="primary" @click="showCreateDialog = true">
        <el-icon><Plus /></el-icon> 新项目
      </el-button>
    </el-header>

    <el-main>
      <div class="project-grid" v-loading="store.loading">
        <el-card
          v-for="p in store.projects"
          :key="p.id"
          class="project-card"
          shadow="hover"
          @click="$router.push(`/project/${p.id}/outline`)"
        >
          <template #header>
            <div class="card-header">
              <span class="card-title">{{ p.name }}</span>
              <el-tag size="small">{{ p.genre || '未分类' }}</el-tag>
            </div>
          </template>
          <div class="card-body">
            <div class="progress-row">
              <span>进度: {{ p.approved_chapters }}/{{ p.total_chapters }} 章</span>
              <el-progress
                :percentage="p.total_chapters ? Math.round(p.approved_chapters / p.total_chapters * 100) : 0"
                :stroke-width="8"
              />
            </div>
            <div class="card-footer">
              <el-tag :type="statusType(p.status)">{{ statusText(p.status) }}</el-tag>
              <span class="date">{{ new Date(p.created_at).toLocaleDateString() }}</span>
            </div>
          </div>
        </el-card>

        <div v-if="!store.loading && store.projects.length === 0" class="empty">
          <el-empty description="还没有作品，点击右上角「新项目」开始创作" />
        </div>
      </div>
    </el-main>

    <el-dialog v-model="showCreateDialog" title="创建新项目" width="500px">
      <el-form :model="form" label-width="80px">
        <el-form-item label="书名">
          <el-input v-model="form.name" placeholder="给你的作品起个名字" />
        </el-form-item>
        <el-form-item label="题材">
          <el-select v-model="form.genre" placeholder="选择题材" style="width: 100%">
            <el-option label="玄幻" value="玄幻" />
            <el-option label="都市" value="都市" />
            <el-option label="科幻" value="科幻" />
            <el-option label="悬疑" value="悬疑" />
            <el-option label="言情" value="言情" />
            <el-option label="系统/穿越" value="系统/穿越" />
            <el-option label="其他" value="其他" />
          </el-select>
        </el-form-item>
        <el-form-item label="笔名">
          <el-input v-model="form.pen_name" placeholder="作者笔名" />
        </el-form-item>
        <el-form-item label="故事描述">
          <el-input
            v-model="form.description"
            type="textarea"
            :rows="4"
            placeholder="用几句话描述你想写一个什么样的故事…"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" @click="create" :disabled="!form.name">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useProjectStore } from '../stores/project'
import { ElMessage, ElMessageBox } from 'element-plus'

const router = useRouter()
const store = useProjectStore()
const showCreateDialog = ref(false)
const form = ref({ name: '', genre: '', description: '', pen_name: '佚名' })

onMounted(() => store.fetchProjects())

async function create() {
  try {
    const project = await store.createProject(form.value)
    showCreateDialog.value = false
    form.value = { name: '', genre: '', description: '', pen_name: '佚名' }
    router.push(`/project/${project.id}/outline`)
  } catch {
    ElMessage.error('创建失败')
  }
}

function statusType(s) {
  return s === 'writing' ? 'warning' : s === 'completed' ? 'success' : 'info'
}
function statusText(s) {
  return s === 'planning' ? '规划中' : s === 'writing' ? '连载中' : '已完结'
}
</script>

<style scoped>
.dashboard { max-width: 1200px; margin: 0 auto; }
.header { display: flex; justify-content: space-between; align-items: center; padding: 24px 0; }
.project-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 20px; }
.project-card { cursor: pointer; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
.card-title { font-weight: 600; font-size: 16px; }
.card-footer { display: flex; justify-content: space-between; align-items: center; margin-top: 12px; }
.date { color: #999; font-size: 13px; }
.empty { grid-column: 1 / -1; }
</style>
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/views/Dashboard.vue
git commit -m "feat: add Dashboard view with project cards and create dialog"
```

### Task 5.4: 大纲编辑器（OutlineEditor）

**File:** Create `frontend/src/views/OutlineEditor.vue`

- [ ] **Step 1: 实现 OutlineEditor.vue**

```vue
<template>
  <div class="outline-editor">
    <el-header class="header">
      <el-button text @click="$router.push('/')">
        <el-icon><ArrowLeft /></el-icon> 返回
      </el-button>
      <h2>{{ project?.name || '加载中…' }}</h2>
      <div class="header-actions">
        <el-button @click="suggestOutline" :loading="suggestLoading">
          <el-icon><MagicStick /></el-icon> AI 建议大纲
        </el-button>
        <el-button @click="$router.push(`/project/${projectId}/settings`)">
          <el-icon><Setting /></el-icon> 设置
        </el-button>
      </div>
    </el-header>

    <el-container class="body">
      <el-aside width="350px" class="tree-panel">
        <el-tree
          :data="treeData"
          node-key="id"
          default-expand-all
          :props="{ label: 'title', children: 'children' }"
          @node-click="selectNode"
          draggable
          @node-drop="handleDrop"
        >
          <template #default="{ data }">
            <span class="tree-node">
              <el-tag :type="levelTag(data.level)" size="small" effect="plain">
                {{ levelText(data.level) }}
              </el-tag>
              <span class="node-title">{{ data.title }}</span>
              <el-tag
                v-if="data.chapter_status"
                :type="statusTag(data.chapter_status)"
                size="small"
                class="status-tag"
              >
                {{ statusText(data.chapter_status) }}
              </el-tag>
            </span>
          </template>
        </el-tree>
        <div class="tree-actions">
          <el-button-group>
            <el-button size="small" @click="addNode('volume')" :disabled="!projectId">+ 卷</el-button>
            <el-button size="small" @click="addNode('chapter')" :disabled="!selectedNode || selectedNode.level === 'section'">+ 章</el-button>
            <el-button size="small" @click="addNode('section')" :disabled="!selectedNode || selectedNode.level === 'volume'">+ 节</el-button>
          </el-button-group>
          <el-button
            v-if="selectedNode"
            size="small"
            type="danger"
            text
            @click="deleteNode"
          >
            <el-icon><Delete /></el-icon>
          </el-button>
        </div>
      </el-aside>

      <el-main class="edit-panel" v-if="selectedNode">
        <el-form label-width="100px">
          <el-form-item label="标题">
            <el-input v-model="editForm.title" />
          </el-form-item>
          <el-form-item label="摘要">
            <el-input v-model="editForm.summary" type="textarea" :rows="3" />
          </el-form-item>
          <el-form-item label="目标字数" v-if="selectedNode.level === 'section'">
            <el-input-number v-model="editForm.target_word_count" :min="500" :max="10000" :step="500" />
          </el-form-item>
          <el-form-item label="备注">
            <el-input v-model="editForm.notes" type="textarea" :rows="2" />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" @click="saveNode">保存</el-button>
            <el-button
              v-if="selectedNode.level === 'chapter'"
              type="success"
              @click="generateChapter"
              :loading="generating"
            >
              生成此章
            </el-button>
          </el-form-item>
        </el-form>
      </el-main>
      <el-main class="edit-panel" v-else>
        <el-empty description="选择左侧大纲节点进行编辑" />
      </el-main>
    </el-container>

    <el-dialog v-model="suggestDialogVisible" title="AI 建议大纲" width="700px">
      <el-form :model="suggestForm" label-width="100px">
        <el-form-item label="卷数">
          <el-input-number v-model="suggestForm.volume_count" :min="1" :max="10" />
        </el-form-item>
        <el-form-item label="每卷章数">
          <el-input-number v-model="suggestForm.chapters_per_volume" :min="3" :max="30" />
        </el-form-item>
      </el-form>
      <div v-if="suggestResult" class="suggest-result">
        <pre>{{ suggestResult }}</pre>
        <el-button type="primary" @click="applySuggestion">应用此大纲</el-button>
      </div>
      <template #footer>
        <el-button @click="suggestDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="doSuggest" :disabled="!project?.description">生成建议</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import { projectAPI, outlineAPI, chapterAPI } from '../api'
import { ElMessage, ElMessageBox } from 'element-plus'

const route = useRoute()
const projectId = computed(() => route.params.id)
const project = ref(null)
const treeData = ref([])
const selectedNode = ref(null)
const editForm = ref({ title: '', summary: '', target_word_count: 3000, notes: '' })
const generating = ref(false)
const suggestLoading = ref(false)
const suggestDialogVisible = ref(false)
const suggestForm = ref({ volume_count: 3, chapters_per_volume: 10, description: '', genre: '' })
const suggestResult = ref('')

onMounted(async () => {
  const { data } = await projectAPI.get(projectId.value)
  project.value = data
  await loadTree()
})

async function loadTree() {
  const { data } = await outlineAPI.getTree(projectId.value)
  treeData.value = data
}

function selectNode(node) {
  selectedNode.value = node
  editForm.value = {
    title: node.title,
    summary: node.summary,
    target_word_count: node.target_word_count,
    notes: node.notes,
  }
}

async function addNode(level) {
  if (!selectedNode.value && level !== 'volume') return
  let parentId = null
  if (level === 'chapter') {
    if (selectedNode.value.level === 'chapter') {
      parentId = selectedNode.value.parent_id
    } else {
      parentId = selectedNode.value.id
    }
  } else if (level === 'section') {
    parentId = selectedNode.value.id
  }
  try {
    await outlineAPI.addNode(projectId.value, {
      project_id: projectId.value,
      parent_id: parentId,
      level,
      title: level === 'volume' ? '新卷' : level === 'chapter' ? '新章' : '新节',
      summary: '',
      target_word_count: level === 'section' ? 1000 : 3000,
    })
    await loadTree()
    ElMessage.success('节点已添加')
  } catch {
    ElMessage.error('添加失败')
  }
}

async function saveNode() {
  try {
    await outlineAPI.updateNode(selectedNode.value.id, editForm.value)
    await loadTree()
    ElMessage.success('已保存')
  } catch {
    ElMessage.error('保存失败')
  }
}

async function deleteNode() {
  try {
    await ElMessageBox.confirm('删除此节点将同时删除其所有子节点和已生成的章节内容，确定？', '警告', {
      confirmButtonText: '确定删除',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await outlineAPI.deleteNode(selectedNode.value.id)
    selectedNode.value = null
    await loadTree()
    ElMessage.success('已删除')
  } catch { /* cancelled */ }
}

async function generateChapter() {
  generating.value = true
  try {
    const { data } = await chapterAPI.generate(selectedNode.value.id)
    if (data.auto_approved) {
      ElMessage.success('章节已自动生成并通过')
    } else {
      ElMessage.success('章节生成完毕，请在审核工作台中查看')
    }
    await loadTree()
    // Navigate to review if not auto-approved
    if (!data.auto_approved) {
      const { data: chapters } = await chapterAPI.get(data.chapter_id)
      if (chapters?.chapter?.id) {
        window.open(`/project/${projectId.value}/review/${chapters.chapter.id}`, '_blank')
      }
    }
  } catch (e) {
    ElMessage.error('生成失败: ' + (e.response?.data?.detail || e.message))
  } finally {
    generating.value = false
  }
}

async function suggestOutline() {
  suggestDialogVisible.value = true
  suggestForm.value.description = project.value?.description || ''
  suggestForm.value.genre = project.value?.genre || ''
}

async function doSuggest() {
  suggestLoading.value = true
  try {
    const { data } = await outlineAPI.suggest(projectId.value, {
      description: suggestForm.value.description || project.value?.description,
      genre: suggestForm.value.genre || project.value?.genre,
      volume_count: suggestForm.value.volume_count,
      chapters_per_volume: suggestForm.value.chapters_per_volume,
    })
    suggestResult.value = data.suggestion
  } catch {
    ElMessage.error('生成建议失败')
  } finally {
    suggestLoading.value = false
  }
}

async function applySuggestion() {
  try {
    const json = JSON.parse(
      suggestResult.value.replace(/```json\n?/g, '').replace(/```\n?/g, '').trim()
    )
    await importOutline(json)
    suggestDialogVisible.value = false
    await loadTree()
    ElMessage.success('大纲已导入')
  } catch {
    ElMessage.error('解析大纲JSON失败，请检查AI返回内容')
  }
}

async function importOutline(nodes, parentId = null) {
  for (let i = 0; i < nodes.length; i++) {
    const n = nodes[i]
    const { data: created } = await outlineAPI.addNode(projectId.value, {
      project_id: projectId.value,
      parent_id: parentId,
      level: n.level,
      title: n.title,
      summary: n.summary || '',
      target_word_count: n.target_word_count || 1000,
    })
    if (n.children && n.children.length > 0) {
      await importOutline(n.children, created.id)
    }
  }
}

function handleDrop(draggingNode, dropNode, dropType) {
  // Basic reorder - update sort_order based on position
  // In production, call outlineAPI.reorder() with new positions
}

function levelTag(l) { return l === 'volume' ? '' : l === 'chapter' ? 'warning' : 'info' }
function levelText(l) { return l === 'volume' ? '卷' : l === 'chapter' ? '章' : '节' }
function statusTag(s) {
  return s === 'approved' ? 'success' : s === 'in_review' ? 'warning' : s === 'drafting' ? '' : 'info'
}
function statusText(s) {
  return s === 'planned' ? '待生成' : s === 'drafting' ? '生成中' : s === 'in_review' ? '待审核' : s === 'approved' ? '已通过' : '已驳回'
}
</script>

<style scoped>
.outline-editor { max-width: 1400px; margin: 0 auto; }
.header { display: flex; justify-content: space-between; align-items: center; padding: 16px 0; }
.body { height: calc(100vh - 100px); }
.tree-panel { border-right: 1px solid #eee; padding: 12px; overflow-y: auto; }
.tree-node { display: flex; align-items: center; gap: 6px; flex: 1; }
.node-title { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tree-actions { margin-top: 12px; display: flex; justify-content: space-between; }
.edit-panel { padding: 24px; }
.suggest-result { margin-top: 16px; }
.suggest-result pre { max-height: 300px; overflow-y: auto; background: #f5f5f5; padding: 12px; border-radius: 4px; font-size: 13px; white-space: pre-wrap; }
.header-actions { display: flex; gap: 8px; }
</style>
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/views/OutlineEditor.vue
git commit -m "feat: add Outline Editor with tree view, AI suggest, and chapter generation"
```

### Task 5.5: 章节审核工作台（ReviewWorkbench）

**File:** Create `frontend/src/views/ReviewWorkbench.vue`

- [ ] **Step 1: 实现 ReviewWorkbench.vue**

```vue
<template>
  <div class="review-workbench">
    <el-header class="header">
      <el-button text @click="$router.push(`/project/${projectId}/outline`)">
        <el-icon><ArrowLeft /></el-icon> 返回大纲
      </el-button>
      <h2>{{ reviewData.title || '加载中…' }}</h2>
      <div class="header-actions">
        <el-button type="primary" @click="approve" :loading="acting">通过</el-button>
        <el-button type="danger" @click="reject" :loading="acting">拒绝并重写</el-button>
      </div>
    </el-header>

    <el-container class="body" v-loading="loading">
      <el-main class="content-panel">
        <div class="chapter-content" v-if="!editing">
          <div v-for="(para, i) in paragraphs" :key="i"
            :class="['paragraph', { highlighted: highlightedLines.has(i + 1) }]"
          >
            {{ para }}
          </div>
        </div>
        <el-input
          v-else
          v-model="editContent"
          type="textarea"
          :rows="25"
          placeholder="编辑章节内容…"
        />
        <div class="edit-toggle">
          <el-button @click="toggleEdit" size="small" :type="editing ? 'primary' : ''">
            {{ editing ? '保存编辑' : '手动编辑' }}
          </el-button>
        </div>
      </el-main>

      <el-aside width="320px" class="review-panel">
        <el-card class="stat-card">
          <template #header><span>字数统计</span></template>
          <div class="stat-row">
            <span>实际字数</span>
            <strong>{{ reviewData.chapter?.actual_word_count || 0 }}</strong>
          </div>
          <div class="stat-row">
            <span>目标字数</span>
            <strong>{{ reviewData.target_word_count || 0 }}</strong>
          </div>
          <div class="stat-row">
            <span>偏差</span>
            <strong :style="{ color: diffColor }">
              {{ reviewData.word_count_diff > 0 ? '+' : '' }}{{ reviewData.word_count_diff || 0 }}
              ({{ reviewData.word_count_diff_pct || 0 }}%)
            </strong>
          </div>
        </el-card>

        <el-card class="review-card">
          <template #header>
            <span>AI 味儿检测</span>
            <el-tag v-if="bannedCount === 0" type="success" size="small">干净</el-tag>
            <el-tag v-else type="danger" size="small">{{ bannedCount }} 处</el-tag>
          </template>
          <div v-if="reviewData.banned_findings?.length">
            <div v-for="(f, i) in reviewData.banned_findings" :key="i" class="finding-item">
              <span class="finding-line">L{{ f.line }}</span>
              <span class="finding-reason">{{ f.reason }}</span>
              <span class="finding-text">"{{ f.text }}"</span>
            </div>
          </div>
          <div v-else class="no-findings">未检测到 AI 痕迹</div>
        </el-card>

        <el-card class="review-card" v-if="reviewData.ai_review_notes && reviewData.ai_review_notes !== '未发现问题'">
          <template #header><span>AI 编辑审读</span></template>
          <div class="ai-review-text">{{ reviewData.ai_review_notes }}</div>
        </el-card>
      </el-aside>
    </el-container>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { chapterAPI } from '../api'
import { ElMessage } from 'element-plus'

const route = useRoute()
const router = useRouter()
const projectId = computed(() => route.params.id)
const chapterId = computed(() => route.params.chapterId)

const reviewData = ref({ chapter: {}, banned_findings: [], ai_review_notes: '' })
const loading = ref(true)
const acting = ref(false)
const editing = ref(false)
const editContent = ref('')

onMounted(async () => {
  try {
    const { data } = await chapterAPI.get(chapterId.value)
    reviewData.value = data
  } catch {
    ElMessage.error('加载章节失败')
  } finally {
    loading.value = false
  }
})

const paragraphs = computed(() => {
  const content = reviewData.value.chapter?.content || ''
  return content.split('\n').filter(p => p.trim())
})

const highlightedLines = computed(() => {
  const lines = new Set()
  if (reviewData.value.banned_findings) {
    reviewData.value.banned_findings.forEach(f => lines.add(f.line))
  }
  return lines
})

const bannedCount = computed(() => reviewData.value.banned_findings?.length || 0)

const diffColor = computed(() => {
  const pct = Math.abs(reviewData.value.word_count_diff_pct || 0)
  return pct > 20 ? '#f56c6c' : pct > 10 ? '#e6a23c' : '#67c23a'
})

async function approve() {
  acting.value = true
  try {
    await chapterAPI.approve(chapterId.value)
    ElMessage.success('章节已通过')
    router.push(`/project/${projectId.value}/outline`)
  } catch {
    ElMessage.error('操作失败')
  } finally {
    acting.value = false
  }
}

async function reject() {
  acting.value = true
  try {
    await chapterAPI.reject(chapterId.value)
    router.push(`/project/${projectId.value}/outline`)
  } catch {
    ElMessage.error('操作失败')
  } finally {
    acting.value = false
  }
}

async function toggleEdit() {
  if (editing.value) {
    try {
      await chapterAPI.updateContent(chapterId.value, { content: editContent.value })
      reviewData.value.chapter.content = editContent.value
      ElMessage.success('已保存')
    } catch {
      ElMessage.error('保存失败')
    }
    editing.value = false
  } else {
    editContent.value = reviewData.value.chapter?.content || ''
    editing.value = true
  }
}
</script>

<style scoped>
.review-workbench { max-width: 1400px; margin: 0 auto; }
.header { display: flex; justify-content: space-between; align-items: center; padding: 16px 0; }
.header-actions { display: flex; gap: 8px; }
.body { height: calc(100vh - 80px); }
.content-panel { padding: 24px; overflow-y: auto; }
.chapter-content { line-height: 2; font-size: 15px; }
.paragraph { margin-bottom: 8px; padding: 4px 8px; border-radius: 3px; }
.paragraph.highlighted { background: #fef0f0; border-left: 3px solid #f56c6c; }
.edit-toggle { margin-top: 16px; text-align: center; }
.review-panel { padding: 12px; overflow-y: auto; }
.stat-row { display: flex; justify-content: space-between; padding: 4px 0; }
.finding-item { padding: 6px 0; border-bottom: 1px solid #f5f5f5; font-size: 13px; }
.finding-line { color: #f56c6c; font-weight: 600; margin-right: 6px; }
.finding-reason { color: #e6a23c; margin-right: 6px; }
.finding-text { color: #909399; }
.no-findings { color: #67c23a; font-size: 14px; }
.ai-review-text { white-space: pre-wrap; font-size: 13px; line-height: 1.6; color: #606266; }
.review-card { margin-top: 12px; }
</style>
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/views/ReviewWorkbench.vue
git commit -m "feat: add Review Workbench with banned-pattern highlighting and approve/reject"
```

### Task 5.6: 项目设置页（ProjectSettings）

**File:** Create `frontend/src/views/ProjectSettings.vue`

- [ ] **Step 1: 实现 ProjectSettings.vue**

```vue
<template>
  <div class="project-settings">
    <el-header class="header">
      <el-button text @click="$router.push(`/project/${projectId}/outline`)">
        <el-icon><ArrowLeft /></el-icon> 返回大纲
      </el-button>
      <h2>项目设置</h2>
    </el-header>

    <el-main class="body">
      <el-card class="section">
        <template #header><span>基本信息</span></template>
        <el-form :model="projectForm" label-width="100px" v-loading="loading">
          <el-form-item label="书名">
            <el-input v-model="projectForm.name" />
          </el-form-item>
          <el-form-item label="笔名">
            <el-input v-model="projectForm.pen_name" />
          </el-form-item>
          <el-form-item label="题材">
            <el-input v-model="projectForm.genre" />
          </el-form-item>
          <el-form-item label="描述">
            <el-input v-model="projectForm.description" type="textarea" :rows="3" />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" @click="saveProject">保存</el-button>
          </el-form-item>
        </el-form>
      </el-card>

      <el-card class="section">
        <template #header><span>风格配置</span></template>
        <div v-if="styles.length === 0" class="empty-styles">暂无风格配置，创建一个吧</div>
        <div v-for="s in styles" :key="s.id" class="style-item">
          <div class="style-info">
            <strong>{{ s.name }}</strong>
            <el-tag v-if="s.is_default" type="success" size="small">默认</el-tag>
          </div>
          <el-button size="small" @click="editStyle(s)">编辑</el-button>
        </div>
        <div class="style-actions">
          <el-button @click="showStyleDialog = true">+ 新建风格</el-button>
          <el-button @click="loadPresets">加载预设模板</el-button>
        </div>
      </el-card>

      <el-card class="section">
        <template #header><span>导出</span></template>
        <el-button @click="exportProject('txt')">导出 TXT</el-button>
        <el-button @click="exportProject('md')">导出 Markdown</el-button>
      </el-card>
    </el-main>

    <el-dialog v-model="showStyleDialog" title="风格配置" width="600px">
      <el-form :model="styleForm" label-width="100px">
        <el-form-item label="名称">
          <el-input v-model="styleForm.name" />
        </el-form-item>
        <el-form-item label="设为默认">
          <el-switch v-model="styleForm.is_default" />
        </el-form-item>
        <el-form-item label="文风基调">
          <el-input v-model="styleForm.rules_json.tone" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item label="对话规则">
          <el-input v-model="styleForm.rules_json.dialogue_rules" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item label="句式规则">
          <el-input v-model="styleForm.rules_json.sentence_rules" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item label="额外指令">
          <el-input v-model="styleForm.rules_json.custom_instructions" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showStyleDialog = false">取消</el-button>
        <el-button type="primary" @click="saveStyle">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="presetDialogVisible" title="选择预设模板" width="500px">
      <div v-for="p in presets" :key="p.id" class="preset-item" @click="applyPreset(p)">
        <strong>{{ p.name }}</strong>
        <p>{{ p.rules?.tone || '' }}</p>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { projectAPI, styleAPI } from '../api'
import { ElMessage } from 'element-plus'

const route = useRoute()
const projectId = computed(() => route.params.id)

const loading = ref(true)
const projectForm = ref({ name: '', pen_name: '', genre: '', description: '' })
const styles = ref([])
const presets = ref([])
const showStyleDialog = ref(false)
const presetDialogVisible = ref(false)
const editingStyleId = ref(null)
const styleForm = ref({
  name: '', is_default: false,
  rules_json: { tone: '', dialogue_rules: '', sentence_rules: '', custom_instructions: '', banned_patterns_enabled: true, banned_patterns: [] },
})

onMounted(async () => {
  const [projRes, styleRes] = await Promise.all([
    projectAPI.get(projectId.value),
    styleAPI.list(projectId.value),
  ])
  projectForm.value = {
    name: projRes.data.name, pen_name: projRes.data.pen_name,
    genre: projRes.data.genre, description: projRes.data.description,
  }
  styles.value = styleRes.data
  loading.value = false
})

async function saveProject() {
  await projectAPI.update(projectId.value, projectForm.value)
  ElMessage.success('已保存')
}

async function saveStyle() {
  try {
    if (editingStyleId.value) {
      await styleAPI.update(editingStyleId.value, styleForm.value)
    } else {
      await styleAPI.create(projectId.value, styleForm.value)
    }
    showStyleDialog.value = false
    const { data } = await styleAPI.list(projectId.value)
    styles.value = data
    ElMessage.success('已保存')
  } catch {
    ElMessage.error('保存失败')
  }
}

function editStyle(s) {
  editingStyleId.value = s.id
  styleForm.value = { name: s.name, is_default: s.is_default, rules_json: typeof s.rules_json === 'string' ? JSON.parse(s.rules_json) : s.rules_json }
  showStyleDialog.value = true
}

async function loadPresets() {
  const { data } = await styleAPI.getPresets()
  presets.value = data
  presetDialogVisible.value = true
}

async function applyPreset(p) {
  await styleAPI.create(projectId.value, {
    name: p.name,
    rules_json: p.rules,
    is_default: styles.value.length === 0,
  })
  presetDialogVisible.value = false
  const { data } = await styleAPI.list(projectId.value)
  styles.value = data
  ElMessage.success('预设模板已加载')
}

async function exportProject(fmt) {
  const { data } = await projectAPI.exportProject(projectId.value, fmt)
  const blob = new Blob([data], { type: 'text/plain' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url; a.download = `${projectForm.value.name || 'novel'}.${fmt}`
  a.click(); URL.revokeObjectURL(url)
}
</script>

<style scoped>
.project-settings { max-width: 800px; margin: 0 auto; }
.header { display: flex; align-items: center; gap: 16px; padding: 16px 0; }
.body { padding: 0; }
.section { margin-bottom: 20px; }
.style-item { display: flex; justify-content: space-between; align-items: center; padding: 8px 0; border-bottom: 1px solid #f5f5f5; }
.style-info { display: flex; gap: 8px; align-items: center; }
.style-actions { margin-top: 12px; display: flex; gap: 8px; }
.empty-styles { color: #999; padding: 12px 0; }
.preset-item { padding: 12px; border-bottom: 1px solid #f5f5f5; cursor: pointer; }
.preset-item:hover { background: #f5f7fa; }
.preset-item p { margin: 4px 0 0; font-size: 13px; color: #666; }
</style>
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/views/ProjectSettings.vue
git commit -m "feat: add Project Settings with style profiles and export"
```

---

## Phase 6: 集成与验证

### Task 6.1: 后端启动验证

- [ ] **Step 1: 启动后端**

```bash
cd backend && python -m uvicorn app.main:app --reload --port 8000
```

- [ ] **Step 2: 验证健康检查**

```bash
curl http://localhost:8000/api/health
```

Expected: `{"status":"ok"}`

- [ ] **Step 3: 验证 API 列表**

```bash
curl http://localhost:8000/api/v1/projects
```

Expected: `[]`

### Task 6.2: 前后端联调

- [ ] **Step 1: 验证完整流程**

1. 启动 MySQL（docker-compose up -d mysql）
2. 启动后端（`cd backend && uvicorn app.main:app --reload`）
3. 启动前端（`cd frontend && npm run dev`）
4. 在浏览器打开 http://localhost:5173
5. 创建项目 → AI 建议大纲 → 应用大纲 → 选择章节 → 生成 → 审核

### Task 6.3: 后端单元测试

**File:** Create `backend/tests/test_services.py`

- [ ] **Step 1: 实现基础测试**

```python
import pytest
from app.services.word_counter import WordCounter
from app.engines.banned_patterns import BannedPatternScanner


def test_word_count():
    assert WordCounter.count("Hello世界这是一个测试abc") == 7
    assert WordCounter.count("") == 0
    assert WordCounter.count("纯英文English") == 0


def test_word_count_check():
    wc = WordCounter()
    assert wc.check(3000, 3000)["ok"] is True
    assert wc.check(2500, 3000)["ok"] is True   # -16.7% within range
    assert wc.check(2000, 3000)["ok"] is False   # -33.3% out of range
    assert wc.check(4000, 3000)["ok"] is False   # +33.3% out of range


def test_banned_pattern_scan():
    scanner = BannedPatternScanner()
    findings = scanner.scan("在这个奇幻的世界里，少年踏上了修炼之路。")
    assert any("开篇套话" in f["reason"] for f in findings)

    findings2 = scanner.scan("他望着远方，心中充满了无尽的期待和梦想。")
    assert len(findings2) == 0
```

- [ ] **Step 2: 运行测试**

```bash
cd backend && pip install pytest && python -m pytest tests/ -v
```

Expected: All tests pass

- [ ] **Step 3: Commit**

```bash
git add backend/tests/
git commit -m "test: add unit tests for word counter and banned patterns"
```

---

## 文件清单总览

```
Novel/
├── .env.example                           [Task 1.1]
├── .gitignore                             [Task 1.1]
├── docker-compose.yml                     [Task 1.2]
├── backend/
│   ├── requirements.txt                   [Task 1.3]
│   ├── app/
│   │   ├── __init__.py                    [Task 1.3]
│   │   ├── main.py                        [Task 1.3]
│   │   ├── config.py                      [Task 1.3]
│   │   ├── database.py                    [Task 1.3]
│   │   ├── models/
│   │   │   ├── __init__.py               [Task 2.1]
│   │   │   ├── project.py                [Task 2.1]
│   │   │   ├── outline.py                [Task 2.1]
│   │   │   ├── chapter.py                [Task 2.1]
│   │   │   └── style.py                  [Task 2.1]
│   │   ├── schemas/
│   │   │   ├── __init__.py               [Task 2.2]
│   │   │   ├── project.py                [Task 2.2]
│   │   │   ├── outline.py                [Task 2.2]
│   │   │   ├── chapter.py                [Task 2.2]
│   │   │   └── style.py                  [Task 2.2]
│   │   ├── services/
│   │   │   ├── __init__.py               [Task 3.8]
│   │   │   ├── deepseek_client.py        [Task 3.1]
│   │   │   ├── context_builder.py        [Task 3.4]
│   │   │   ├── draft_generator.py        [Task 3.5]
│   │   │   ├── style_reviewer.py         [Task 3.6]
│   │   │   ├── word_counter.py           [Task 3.7]
│   │   │   └── harness.py                [Task 3.8]
│   │   ├── engines/
│   │   │   ├── __init__.py               [Task 3.2]
│   │   │   ├── banned_patterns.py        [Task 3.2]
│   │   │   └── style_engine.py           [Task 3.3]
│   │   └── routers/
│   │       ├── __init__.py               [Task 4.1]
│   │       ├── projects.py               [Task 4.1]
│   │       ├── outlines.py               [Task 4.2]
│   │       ├── chapters.py               [Task 4.3]
│   │       ├── styles.py                 [Task 4.4]
│   │       └── export.py                 [Task 4.5]
│   ├── resources/
│   │   ├── banned_patterns.json          [Task 2.3]
│   │   └── style_presets.json            [Task 2.3]
│   └── tests/
│       └── test_services.py              [Task 6.3]
├── frontend/
│   ├── package.json                       [Task 1.4]
│   ├── vite.config.js                     [Task 1.4]
│   └── src/
│       ├── main.js                        [Task 1.4]
│       ├── App.vue                        [Task 1.4]
│       ├── router/
│       │   └── index.js                   [Task 1.4]
│       ├── api/
│       │   └── index.js                   [Task 5.1]
│       ├── stores/
│       │   └── project.js                 [Task 5.2]
│       └── views/
│           ├── Dashboard.vue              [Task 5.3]
│           ├── OutlineEditor.vue          [Task 5.4]
│           ├── ReviewWorkbench.vue        [Task 5.5]
│           └── ProjectSettings.vue        [Task 5.6]
└── docs/
    └── superpowers/
        ├── specs/
        │   └── 2026-06-17-novel-writing-harness-design.md
        └── plans/
            └── 2026-06-17-novel-writing-harness.md
```
