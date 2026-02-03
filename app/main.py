from fastapi import FastAPI

from app.db.session import init_db
from app.api.call import router as call_router

app = FastAPI(
    title="AI PBX Voice Backend",
    version="1.0.0",
)


@app.on_event("startup")
async def on_startup():
    await init_db()


app.include_router(call_router, prefix="/v1")
