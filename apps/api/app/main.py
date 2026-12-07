from fastapi import FastAPI

from app.catalog.router import router as catalog_router
from app.comparisons.router import router as comparisons_router
from app.core.api import install_errors
from app.ops.router import router as ops_router
from app.rag.router import router as rag_router
from app.sources.router import router as sources_router

app = FastAPI(title="AI Atlas", version="0.4.0")
install_errors(app)
for router in (
    ops_router,
    catalog_router,
    comparisons_router,
    rag_router,
    sources_router,
):
    app.include_router(router)
