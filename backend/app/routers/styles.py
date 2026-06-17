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
