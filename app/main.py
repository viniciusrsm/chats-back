from contextlib import asynccontextmanager

from fastapi import FastAPI

from .api.router import api_router
from .core.config import get_settings
from .core.database import engine, init_models
from .services.connection_manager import ConnectionManager
from .services.redis_pubsub import RedisPubSub


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_models()
    app.state.connection_manager = ConnectionManager()

    settings = get_settings()
    app.state.redis_pubsub = RedisPubSub(settings.redis_url, app.state.connection_manager)
    await app.state.redis_pubsub.start()

    yield

    await app.state.redis_pubsub.stop()
    await engine.dispose()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, debug=settings.debug, lifespan=lifespan)
    app.include_router(api_router)
    return app


app = create_app()
