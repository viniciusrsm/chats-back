from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_session
from ...models import Message, Room
from ...schemas import MessageOut, RoomCreate, RoomOut

router = APIRouter(prefix="/rooms", tags=["rooms"])

@router.post("", response_model=RoomOut, status_code=status.HTTP_201_CREATED)
async def create_room(
    payload: RoomCreate, session: AsyncSession = Depends(get_session)
) -> RoomOut:
    result = await session.execute(select(Room).where(Room.name == payload.name))
    existing = result.scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="room_exists")

    room = Room(name=payload.name)
    session.add(room)
    await session.commit()
    await session.refresh(room)
    return room


@router.get("", response_model=list[RoomOut])
async def list_rooms(session: AsyncSession = Depends(get_session)) -> list[RoomOut]:
    result = await session.execute(select(Room).order_by(Room.created_at.asc()))
    return list(result.scalars().all())


@router.get("/{room_id}/messages", response_model=list[MessageOut])
async def list_messages(
    room_id: UUID,
    limit: int = 50,
    offset: int = 0,
    session: AsyncSession = Depends(get_session),
) -> list[MessageOut]:
    safe_limit = max(1, min(limit, 200))
    result = await session.execute(
        select(Message)
        .where(Message.room_id == room_id)
        .order_by(Message.created_at.desc())
        .limit(safe_limit)
        .offset(max(offset, 0))
    )
    messages = list(result.scalars().all())
    messages.reverse()
    return messages
