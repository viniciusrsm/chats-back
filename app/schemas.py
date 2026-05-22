from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class RoomCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class RoomOut(BaseModel):
    id: UUID
    name: str
    created_at: datetime

    model_config = {"from_attributes": True}


class MessageCreate(BaseModel):
    user: str = Field(min_length=1, max_length=80)
    text: str = Field(min_length=1, max_length=5000)


class MessageIn(MessageCreate):
    room: UUID
    ts: Optional[datetime] = None


class MessageOut(BaseModel):
    id: UUID
    room_id: UUID
    user: str
    text: str
    created_at: datetime

    model_config = {"from_attributes": True}


class WSMessageIn(BaseModel):
    room: Optional[UUID] = None
    user: str = Field(min_length=1, max_length=80)
    text: str = Field(min_length=1, max_length=5000)
