"""智能客服接口（开发文档 §8.3）。"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.infrastructure.database import get_db
from app.models.user import User
from app.schemas.agent import ChatRequest, ChatResponse, MessageOut, RepairConfirmRequest, SessionOut
from app.schemas.common import MessageResponse
from app.services import agent_service

router = APIRouter(prefix="/agent", tags=["智能客服"])


@router.post("/chat", response_model=ChatResponse, summary="发送客服消息")
def chat(payload: ChatRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return agent_service.chat(db, user, payload.message, payload.session_id)


@router.get("/sessions", response_model=list[SessionOut], summary="会话列表")
def list_sessions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return agent_service.list_sessions(db, user)


@router.get("/sessions/{session_id}", response_model=list[MessageOut], summary="会话历史")
def session_messages(session_id: str, user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    return agent_service.get_messages(db, user, session_id)


@router.delete("/sessions/{session_id}", response_model=MessageResponse, summary="关闭会话")
def close_session(session_id: str, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    agent_service.close_session(db, user, session_id)
    return {"message": "会话已关闭"}


@router.post("/repair/confirm", summary="确认智能报修信息并创建工单")
def confirm_repair(payload: RepairConfirmRequest, user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    return agent_service.confirm_repair(db, user, payload)
