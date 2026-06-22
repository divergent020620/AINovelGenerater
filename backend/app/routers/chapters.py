import json
import re
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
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


@router.post("/chapters/generate/{outline_node_id}/stream")
async def generate_chapter_stream(outline_node_id: str, db: Session = Depends(get_db)):
    harness = Harness(db)
    return StreamingResponse(
        harness.run_stream(outline_node_id),
        media_type="text/event-stream",
        headers={"X-Accel-Buffering": "no", "Cache-Control": "no-cache"},
    )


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
