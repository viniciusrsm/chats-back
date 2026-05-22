from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, status
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_session
from ...models import Message, Room
from ...schemas import WSMessageIn

router = APIRouter(prefix="/ws", tags=["ws"])


@router.websocket("/rooms/{room_id}")
async def websocket_room(
    websocket: WebSocket, room_id: UUID, session: AsyncSession = Depends(get_session)
) -> None:
    result = await session.execute(select(Room).where(Room.id == room_id))
    room = result.scalar_one_or_none()
    if room is None:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    manager = websocket.app.state.connection_manager
    pubsub = websocket.app.state.redis_pubsub
    room_key = str(room_id)

    await manager.connect(room_key, websocket)

    try:
        while True:
            data = await websocket.receive_json()
            try:
                message_in = WSMessageIn.model_validate(data)
            except ValidationError:
                await websocket.send_json({"error": "invalid_message"})
                continue

            timestamp = datetime.now(timezone.utc)
            db_message = Message(
                room_id=room_id, user=message_in.user, text=message_in.text, created_at=timestamp
            )
            session.add(db_message)
            await session.commit()

            payload = {
                "room": room_key,
                "user": message_in.user,
                "text": message_in.text,
                "ts": timestamp.isoformat(),
            }
            await pubsub.publish(room_key, payload)
    except WebSocketDisconnect:
        manager.disconnect(room_key, websocket)
    except Exception:
        manager.disconnect(room_key, websocket)
        await websocket.close(code=status.WS_1011_INTERNAL_ERROR)
