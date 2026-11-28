"""公共依赖：当前用户、角色校验、分页参数。"""
from __future__ import annotations

from typing import Callable

from fastapi import Depends, Query, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.enums import Role, UserStatus
from app.core.exceptions import AuthError, PermissionDenied
from app.core.security import decode_token
from app.infrastructure.database import get_db
from app.models.user import User

bearer = HTTPBearer(auto_error=False, description="Bearer 访问令牌")


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if not credentials:
        raise AuthError("请先登录")
    payload = decode_token(credentials.credentials, expected_type="access")
    user = db.get(User, int(payload["sub"]))
    if not user:
        raise AuthError("账号不存在")
    if user.status != UserStatus.ACTIVE.value:
        raise AuthError("账号已被停用", code=40102)
    return user


def require_roles(*roles: str) -> Callable:
    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise PermissionDenied("当前角色无权访问该功能")
        return user

    return checker


CurrentUser = Depends(get_current_user)
AdminUser = Depends(require_roles(Role.ADMIN.value))
SupportUser = Depends(require_roles(Role.SUPPORT.value, Role.ADMIN.value))
StaffUser = Depends(require_roles(Role.REPAIRER.value))


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


class PageParams:
    def __init__(
        self,
        page: int = Query(1, ge=1, description="页码"),
        size: int = Query(10, ge=1, le=100, description="每页条数"),
    ):
        self.page = page
        self.size = size
