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
    if "api_key" in data:
        # Store API key (encrypted in production)
        import os
        os.environ["DEEPSEEK_API_KEY"] = data["api_key"]
    db.commit()
    return {"ok": True}
