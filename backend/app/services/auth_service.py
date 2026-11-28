"""登录、令牌刷新与登出。"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.enums import UserStatus
from app.core.exceptions import AppError, AuthError, ErrCode, RateLimitError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    token_digest,
    verify_password,
)
from app.infrastructure.cache import get_cache
from app.models.base import now
from app.models.user import RefreshToken, User
from app.repositories.user import RefreshTokenRepository, UserRepository

LOGIN_LIMIT_PER_MINUTE = 10


def _check_rate_limit(username: str, ip: str) -> None:
    cache = get_cache()
    key = f"login:fail:{username}:{ip}"
    if (cache.get_json(key) or 0) >= LOGIN_LIMIT_PER_MINUTE:
        raise RateLimitError("登录失败次数过多，请 1 分钟后再试")


def _record_failure(username: str, ip: str) -> None:
    get_cache().incr_with_ttl(f"login:fail:{username}:{ip}", 60)


def _clear_failure(username: str, ip: str) -> None:
    get_cache().delete(f"login:fail:{username}:{ip}")


def login(db: Session, username: str, password: str, ip: str) -> dict:
    _check_rate_limit(username, ip)
    repo = UserRepository(db)
    user = repo.get_by_username(username)
    if not user or not verify_password(password, user.password_hash):
        _record_failure(username, ip)
        raise AuthError("用户名或密码不正确")
    if user.status != UserStatus.ACTIVE.value:
        raise AppError("账号已被停用，请联系管理员", status_code=403)
    _clear_failure(username, ip)

    user.last_login_at = now()
    access_token, expires_in = create_access_token(user.id, user.role)
    refresh_token, refresh_expires = create_refresh_token(user.id)
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=token_digest(refresh_token),
            expires_at=refresh_expires.replace(tzinfo=None),
        )
    )
    db.commit()
    db.refresh(user)
    return {
        "access_token": access_token,
        "expires_in": expires_in,
        "refresh_token": refresh_token,
        "refresh_expires_at": refresh_expires,
        "user": user,
    }


def refresh(db: Session, refresh_token: str | None) -> dict:
    if not refresh_token:
        raise AuthError("登录状态已失效，请重新登录")
    payload = decode_token(refresh_token, expected_type="refresh")
    repo = RefreshTokenRepository(db)
    record = repo.get_by_hash(token_digest(refresh_token))
    if not record or record.revoked_at is not None:
        raise AuthError("登录状态已失效，请重新登录", code=ErrCode.TOKEN_INVALID)
    if record.expires_at < datetime.now():
        repo.revoke(record)
        db.commit()
        raise AuthError("登录状态已过期，请重新登录", code=ErrCode.TOKEN_EXPIRED)

    user = db.get(User, int(payload["sub"]))
    if not user or user.status != UserStatus.ACTIVE.value:
        raise AuthError("账号不可用", code=ErrCode.TOKEN_INVALID)

    # 轮换：旧 refresh 立即失效，签发新的
    repo.revoke(record)
    access_token, expires_in = create_access_token(user.id, user.role)
    new_refresh, new_expires = create_refresh_token(user.id)
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=token_digest(new_refresh),
            expires_at=new_expires.replace(tzinfo=None),
        )
    )
    db.commit()
    return {
        "access_token": access_token,
        "expires_in": expires_in,
        "refresh_token": new_refresh,
        "refresh_expires_at": new_expires,
        "user": user,
    }


def logout(db: Session, refresh_token: str | None) -> None:
    if not refresh_token:
        return
    repo = RefreshTokenRepository(db)
    record = repo.get_by_hash(token_digest(refresh_token))
    if record and record.revoked_at is None:
        repo.revoke(record)
        db.commit()


def revoke_all(db: Session, user_id: int) -> None:
    for token in db.query(RefreshToken).filter(RefreshToken.user_id == user_id).all():
        if token.revoked_at is None:
            token.revoked_at = now()
    db.commit()


def ensure_utc(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
