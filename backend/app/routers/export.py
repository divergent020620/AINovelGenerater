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
