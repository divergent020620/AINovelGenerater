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
  {{{{
    "level": "volume",
    "title": "第一卷标题",
    "summary": "本卷简介",
    "children": [
      {{{{
        "level": "chapter",
        "title": "第一章标题",
        "summary": "本章简介",
        "children": [
          {{{{ "level": "section", "title": "第1节标题", "summary": "本节内容摘要", "target_word_count": 1000 }}}},
          {{{{ "level": "section", "title": "第2节标题", "summary": "本节内容摘要", "target_word_count": 1000 }}}}
        ]
      }}}}
    ]
  }}}}
]
```

只输出 JSON，不要任何解释文字。"""

    result = deepseek.chat(prompt, "请生成大纲 JSON", temperature=settings.SUGGEST_TEMPERATURE, max_tokens=settings.SUGGEST_MAX_TOKENS)
    return {
        "suggestion": result["content"],
        "success": result["success"],
        "error": result.get("error"),
    }
