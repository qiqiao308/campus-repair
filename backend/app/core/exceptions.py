"""统一错误码与业务异常。

客户端只会收到 {code, message, detail, request_id}，绝不返回堆栈信息。
"""
from __future__ import annotations

from typing import Any


class ErrCode:
    BAD_REQUEST = 40000
    VALIDATION_FAILED = 40001
    UNAUTHORIZED = 40100
    TOKEN_EXPIRED = 40101
    TOKEN_INVALID = 40102
    FORBIDDEN = 40300
    NOT_FOUND = 40400
    CONFLICT = 40900
    RATE_LIMITED = 42900
    INTERNAL = 50000
    LLM_UNAVAILABLE = 50300


class AppError(Exception):
    """业务异常：由全局处理器转换为标准错误响应。"""

    status_code = 400
    code = ErrCode.BAD_REQUEST

    def __init__(self, message: str, *, code: int | None = None, status_code: int | None = None,
                 detail: Any = None):
        super().__init__(message)
        self.message = message
        if code is not None:
            self.code = code
        if status_code is not None:
            self.status_code = status_code
        self.detail = detail


class NotFoundError(AppError):
    status_code = 404
    code = ErrCode.NOT_FOUND

    def __init__(self, message: str = "资源不存在", detail: Any = None):
        super().__init__(message, detail=detail)


class PermissionDenied(AppError):
    status_code = 403
    code = ErrCode.FORBIDDEN

    def __init__(self, message: str = "无权执行该操作"):
        super().__init__(message)


class ConflictError(AppError):
    status_code = 409
    code = ErrCode.CONFLICT

    def __init__(self, message: str = "当前状态不允许该操作"):
        super().__init__(message)


class AuthError(AppError):
    status_code = 401
    code = ErrCode.UNAUTHORIZED

    def __init__(self, message: str = "请先登录", code: int | None = None):
        super().__init__(message, code=code)


class RateLimitError(AppError):
    status_code = 429
    code = ErrCode.RATE_LIMITED

    def __init__(self, message: str = "操作过于频繁，请稍后再试"):
        super().__init__(message)
