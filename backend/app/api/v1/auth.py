"""认证接口：注册、登录、刷新、登出。"""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.api.deps import client_ip, get_current_user
from app.core.config import get_settings
from app.infrastructure.database import get_db
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.user import LoginRequest, RegisterRequest, TokenResponse
from app.services import auth_service, user_service

router = APIRouter(prefix="/auth", tags=["认证"])

REFRESH_COOKIE = "cr_refresh"
COOKIE_PATH = "/api/v1/auth"


def _set_refresh_cookie(response: Response, token: str, expires_at: datetime) -> None:
    settings = get_settings()
    response.set_cookie(
        key=REFRESH_COOKIE,
        value=token,
        max_age=settings.refresh_token_expire_days * 24 * 3600,
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        path=COOKIE_PATH,
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(REFRESH_COOKIE, path=COOKIE_PATH)


@router.post("/register", response_model=TokenResponse, summary="学生注册")
def register(payload: RegisterRequest, response: Response, db: Session = Depends(get_db)):
    user = user_service.register(db, payload.username, payload.password, payload.real_name, payload.phone)
    result = auth_service.login(db, payload.username, payload.password, ip="register")
    _set_refresh_cookie(response, result["refresh_token"], result["refresh_expires_at"])
    return {
        "access_token": result["access_token"],
        "expires_in": result["expires_in"],
        "user": user_service.to_user_out(user),
    }


@router.post("/login", response_model=TokenResponse, summary="登录")
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    result = auth_service.login(db, payload.username, payload.password, client_ip(request))
    _set_refresh_cookie(response, result["refresh_token"], result["refresh_expires_at"])
    return {
        "access_token": result["access_token"],
        "expires_in": result["expires_in"],
        "user": user_service.to_user_out(result["user"]),
    }


@router.post("/refresh", response_model=TokenResponse, summary="刷新访问令牌")
def refresh(request: Request, response: Response, db: Session = Depends(get_db)):
    token = request.cookies.get(REFRESH_COOKIE)
    try:
        result = auth_service.refresh(db, token)
    except Exception:
        _clear_refresh_cookie(response)
        raise
    _set_refresh_cookie(response, result["refresh_token"], result["refresh_expires_at"])
    return {
        "access_token": result["access_token"],
        "expires_in": result["expires_in"],
        "user": user_service.to_user_out(result["user"]),
    }


@router.post("/logout", response_model=MessageResponse, summary="登出")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    auth_service.logout(db, request.cookies.get(REFRESH_COOKIE))
    _clear_refresh_cookie(response)
    return {"message": "已退出登录"}
