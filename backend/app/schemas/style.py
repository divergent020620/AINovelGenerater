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
