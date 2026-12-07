from fastapi import FastAPI

from app.ops.router import router as ops_router

app = FastAPI(title="AI Atlas", version="0.1.0")
app.include_router(ops_router)
