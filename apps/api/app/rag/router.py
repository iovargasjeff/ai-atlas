from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy.engine import Engine

from app.core.api import database
from app.rag.quota import charge_quota, check_service
from app.rag.schemas import ChatRequest, ChatResponse
from app.rag.service import bounded_answer

router = APIRouter(prefix="/v1", tags=["rag"])


@router.post("/chat", response_model=ChatResponse)
def chat(
    body: ChatRequest, request: Request, engine: Annotated[Engine, Depends(database)]
) -> ChatResponse:
    actor = check_service(request)
    charge_quota(engine, actor)
    return bounded_answer(engine, body)
