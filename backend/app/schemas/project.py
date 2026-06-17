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
