from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.project import Project
from app.models.outline import OutlineNode
from app.models.chapter import Chapter
import os
from app.config import settings as app_settings
from app.schemas.project import ProjectCreate, ProjectUpdate, ProjectOut, ProjectListOut, ModelSettingsUpdate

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


# Model settings — read/write .env directly
def _get_env_path():
    # Use settings.py location to find project root
    import app.config
    cfg_dir = os.path.dirname(os.path.abspath(app.config.__file__))  # app/
    backend_dir = os.path.dirname(cfg_dir)  # backend/
    return os.path.join(os.path.dirname(backend_dir), ".env")  # Novel/


@router.get("/settings/model")
def get_model_settings():
    path = _get_env_path()
    defaults = {
        "DEEPSEEK_MODEL": app_settings.DEEPSEEK_MODEL,
        "DRAFT_TEMPERATURE": str(app_settings.DRAFT_TEMPERATURE),
        "DRAFT_MAX_TOKENS": str(app_settings.DRAFT_MAX_TOKENS),
        "DRAFT_TOP_P": str(app_settings.DRAFT_TOP_P),
        "DRAFT_FREQUENCY_PENALTY": str(app_settings.DRAFT_FREQUENCY_PENALTY),
        "REVIEW_TEMPERATURE": str(app_settings.REVIEW_TEMPERATURE),
        "REVIEW_MAX_TOKENS": str(app_settings.REVIEW_MAX_TOKENS),
        "SUGGEST_TEMPERATURE": str(app_settings.SUGGEST_TEMPERATURE),
        "SUGGEST_MAX_TOKENS": str(app_settings.SUGGEST_MAX_TOKENS),
        "THINKING_MODE": "true" if app_settings.THINKING_MODE else "false",
        "THINKING_BUDGET": str(app_settings.THINKING_BUDGET),
        "REASONING_EFFORT": app_settings.REASONING_EFFORT,
    }
    values = dict(defaults)
    if os.path.exists(path):
        for line in open(path, "r", encoding="utf-8"):
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                key, val = line.split("=", 1)
                if key in defaults:
                    values[key] = val.strip()
    return {
        "model": values.get("DEEPSEEK_MODEL", "deepseek-chat"),
        "draft_temperature": float(values["DRAFT_TEMPERATURE"]),
        "draft_max_tokens": int(values["DRAFT_MAX_TOKENS"]),
        "draft_top_p": float(values["DRAFT_TOP_P"]),
        "draft_frequency_penalty": float(values["DRAFT_FREQUENCY_PENALTY"]),
        "review_temperature": float(values["REVIEW_TEMPERATURE"]),
        "review_max_tokens": int(values["REVIEW_MAX_TOKENS"]),
        "suggest_temperature": float(values["SUGGEST_TEMPERATURE"]),
        "suggest_max_tokens": int(values["SUGGEST_MAX_TOKENS"]),
        "thinking_mode": values.get("THINKING_MODE", "false").lower() == "true",
        "thinking_budget": int(values.get("THINKING_BUDGET", "16000")),
        "reasoning_effort": values.get("REASONING_EFFORT", "high"),
    }


@router.put("/settings/model")
def update_model_settings(data: ModelSettingsUpdate):
    path = _get_env_path()
    if not os.path.exists(path):
        return {"ok": False, "error": ".env not found"}
    with open(path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    updates = {
        "DEEPSEEK_MODEL": data.model,
        "DRAFT_TEMPERATURE": str(data.draft_temperature),
        "DRAFT_MAX_TOKENS": str(data.draft_max_tokens),
        "DRAFT_TOP_P": str(data.draft_top_p),
        "DRAFT_FREQUENCY_PENALTY": str(data.draft_frequency_penalty),
        "REVIEW_TEMPERATURE": str(data.review_temperature),
        "REVIEW_MAX_TOKENS": str(data.review_max_tokens),
        "SUGGEST_TEMPERATURE": str(data.suggest_temperature),
        "SUGGEST_MAX_TOKENS": str(data.suggest_max_tokens),
        "THINKING_MODE": "true" if data.thinking_mode else "false",
        "THINKING_BUDGET": str(data.thinking_budget),
        "REASONING_EFFORT": data.reasoning_effort,
    }

    pending = dict(updates)
    new_lines = []
    for line in lines:
        updated = False
        for key in list(pending.keys()):
            if line.strip().startswith(f"{key}=") or line.strip().startswith(f"{key} ="):
                new_lines.append(f"{key}={pending[key]}\n")
                del pending[key]
                updated = True
                break
        if not updated:
            new_lines.append(line)

    for key, val in pending.items():
        new_lines.append(f"{key}={val}\n")

    with open(path, "w", encoding="utf-8") as f:
        f.writelines(new_lines)

    from dotenv import load_dotenv
    load_dotenv(override=True)
    return {"ok": True}
