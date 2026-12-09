from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .constants import LANGUAGES, LANGUAGES_SHORT, LEVELS
from .database import engine
from .routers import admin, ai, auth, rooms, users
from .seed import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield
    await engine.dispose()


app = FastAPI(title="LinguaChat API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(rooms.router)
app.include_router(rooms.ws_router)
app.include_router(admin.router)
app.include_router(ai.router)


@app.get("/api/meta", tags=["meta"])
async def meta():
    return {"languages": LANGUAGES, "short": LANGUAGES_SHORT, "levels": LEVELS}


@app.get("/api/health", tags=["meta"])
async def health():
    return {"status": "ok"}
