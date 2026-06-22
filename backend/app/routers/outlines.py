import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.outline import OutlineNode
from app.models.chapter import Chapter
from app.schemas.outline import (
    OutlineNodeCreate, OutlineNodeUpdate, OutlineNodeOut,
    OutlineReorder, OutlineSuggestRequest,
)
from app.config import settings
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


def _build_suggest_prompt(data: OutlineSuggestRequest) -> tuple[str, str]:
    system = """你是顶级网文大纲策划人，为起点/番茄小说设计章纲。你设计的章纲以"章"为最小叙事单元——每章只讲一件事、一个场景。

## 粒度标准（铁律）
- 1 卷 = 一个完整故事弧（如"外门风云""宗门大比""秘境探险"），8-15 章
- 1 章 = 一个具体事件/场景（如"第一次炼丹失败""深夜撞见师姐秘密"），约 2000-4000 字
- 1 节 = 事件中的一个步骤/镜头（如"收集药材"→"开炉起火"→"炸炉逃走"），约 1000-1500 字

## 错误 vs 正确
❌ 错误："第一章：主角加入宗门，通过考核，获得功法，结识师兄"
   → 这是 4 章的事，挤进 1 章了！
✅ 正确：
   第一章「报名处碰壁」— 报名被拒，因资质评为下等
   第二章「展露天资」— 意外触发测试石碑异象，惊动长老
   第三章「破格录取」— 长老破例收入门下，但引来同门嫉妒
   第四章「下马威」— 师兄故意刁难，分配杂役工作

## 要求
- 每章标题是具体场景（人物+动作+冲突），不是抽象概括
- 每节摘要写这个镜头里"发生了什么"，不是"本章要讲什么"
- 章节之间要有因果链条——前一章的事件导致后一章的冲突
- 每卷要有清晰的三段结构：铺垫（前30%章）→ 冲突升级（中40%章）→ 高潮/转折（后30%章）
- 直接输出紧凑 JSON，不要任何解释、markdown 标记"""
    user = f"""小说设定：
- 题材：{data.genre}
- 故事核心：{data.description}

按照上述粒度标准，生成 {data.volume_count} 卷，每卷 {data.chapters_per_volume} 章，每章 2-3 节。

紧凑 JSON 格式（l=level, t=title, s=summary, c=children, w=target_word_count）：

[
  {{
    "l": "volume", "t": "卷标题（如：外门风云）", "s": "本卷的主要冲突和走向",
    "c": [
      {{
        "l": "chapter", "t": "章标题（具体场景如：报名处碰壁）", "s": "这一章发生的具体事件",
        "c": [
          {{ "l": "section", "t": "节标题", "s": "本节的场景/动作/对话内容", "w": 1000 }},
          {{ "l": "section", "t": "节标题", "s": "本节的场景/动作/对话内容", "w": 1000 }}
        ]
      }}
    ]
  }}
]

只输出纯 JSON 数组，不要 ``` 包裹。"""
    return system, user


@router.post("/projects/{project_id}/outline/suggest")
def suggest_outline(project_id: str, data: OutlineSuggestRequest, db: Session = Depends(get_db)):
    system, user = _build_suggest_prompt(data)
    result = deepseek.chat(system, user, temperature=settings.SUGGEST_TEMPERATURE, max_tokens=settings.SUGGEST_MAX_TOKENS)
    return {
        "suggestion": result["content"],
        "success": result["success"],
        "error": result.get("error"),
    }


@router.post("/projects/{project_id}/outline/suggest/stream")
async def suggest_outline_stream(project_id: str, data: OutlineSuggestRequest):
    from starlette.responses import StreamingResponse
    system, user = _build_suggest_prompt(data)

    async def event_stream():
        full = ""
        try:
            async for chunk in deepseek.chat_stream(system, user, temperature=settings.SUGGEST_TEMPERATURE, max_tokens=settings.SUGGEST_MAX_TOKENS):
                full += chunk
                yield f"data: {json.dumps({'type': 'chunk', 'text': chunk})}\n\n"
            yield f"data: {json.dumps({'type': 'done', 'success': True, 'full_text': full})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
