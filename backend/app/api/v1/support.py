"""人工客服接口。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import SupportUser, get_current_user
from app.infrastructure.database import get_db
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.notification import (
    SupportMessageCreate,
    SupportMessageOut,
    SupportSessionCreate,
    SupportSessionOut,
)
from app.services import support_service

router = APIRouter(prefix="/support", tags=["人工客服"])


@router.post("/sessions", response_model=SupportSessionOut, summary="客户申请人工协助")
def create_session(payload: SupportSessionCreate, user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    session = support_service.create_session(db, user, payload.subject, payload.message)
    return support_service._serialize(session)


@router.get("/sessions", response_model=list[SupportSessionOut], summary="会话列表")
def list_sessions(status: str | None = Query(None), user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    return support_service.list_sessions(db, user, status)


@router.get("/sessions/{session_id}", summary="会话详情与消息")
def get_session(session_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return support_service.get_detail(db, session_id, user)


@router.post("/sessions/{session_id}/messages", response_model=SupportMessageOut, summary="发送消息")
def send_message(session_id: int, payload: SupportMessageCreate, user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    return support_service.send_message(db, session_id, user, payload.content)


@router.post("/sessions/{session_id}/claim", summary="客服接入会话")
def claim(session_id: int, support: User = SupportUser, db: Session = Depends(get_db)):
    return support_service.claim(db, session_id, support)


@router.post("/sessions/{session_id}/close", response_model=MessageResponse, summary="结束会话")
def close(session_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    support_service.close(db, session_id, user)
    return {"message": "会话已结束"}
