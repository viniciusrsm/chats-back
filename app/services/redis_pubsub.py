import asyncio
import contextlib
import json

from redis.asyncio import Redis

from .connection_manager import ConnectionManager


class RedisPubSub:
    def __init__(self, redis_url: str, manager: ConnectionManager) -> None:
        self._manager = manager
        self._redis = Redis.from_url(redis_url, decode_responses=True)
        self._pubsub = self._redis.pubsub()
        self._task: asyncio.Task | None = None

    async def start(self) -> None:
        await self._pubsub.psubscribe("room:*")
        self._task = asyncio.create_task(self._listen())

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
        await self._pubsub.close()
        await self._redis.close()

    async def publish(self, room_id: str, payload: dict) -> None:
        await self._redis.publish(f"room:{room_id}", json.dumps(payload))

    async def _listen(self) -> None:
        async for message in self._pubsub.listen():
            if not message or message.get("type") not in {"pmessage", "message"}:
                continue
            data = message.get("data")
            if not data:
                continue
            try:
                payload = json.loads(data)
            except json.JSONDecodeError:
                continue
            room = payload.get("room")
            if not room:
                continue
            await self._manager.broadcast(str(room), payload)
