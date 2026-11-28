"""应用入口：中间件、异常处理、路由注册与启动自检。"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1 import api_router
from app.core.config import describe_settings, get_settings
from app.core.exceptions import AppError, ErrCode
from app.core.logging import request_id_ctx, setup_logging
from app.core.middleware import RequestContextMiddleware, SecurityHeadersMiddleware
from app.infrastructure.cache import get_cache
from app.infrastructure.database import create_all, create_database_if_missing

settings = get_settings()
setup_logging(settings.log_level)
logger = logging.getLogger("app.main")


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info("应用启动", extra={"extra_info": describe_settings()})
    create_database_if_missing()
    create_all()

    if settings.auto_seed:
        from scripts.seed_data import seed

        seed()

    cache = get_cache()
    if cache.ping():
        logger.info("Redis 连接正常")
    else:
        logger.warning("Redis 不可用，已降级为进程内缓存（业务数据仍以 MySQL 为准）")
    yield
    logger.info("应用已停止")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "基于 LangGraph 的校园设施报修系统后端 API。\n\n"
        "- 客户端：学生 / 维修人员 / 客服\n"
        "- 管理端：管理员\n"
        "- 鉴权：JWT 访问令牌（30 分钟）+ HttpOnly 刷新令牌（7 天，自动轮换）"
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)


# ---------------- 异常处理 ----------------
def _error(status: int, code: int, message: str, detail=None) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={
            "code": code,
            "message": message,
            "detail": detail,
            "request_id": request_id_ctx.get(),
        },
    )


@app.exception_handler(AppError)
async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
    return _error(exc.status_code, exc.code, exc.message, exc.detail)


@app.exception_handler(RequestValidationError)
async def handle_validation(_: Request, exc: RequestValidationError) -> JSONResponse:
    detail = [
        {"field": ".".join(str(part) for part in item.get("loc", [])[1:]), "message": item.get("msg", "")}
        for item in exc.errors()
    ]
    return _error(422, ErrCode.VALIDATION_FAILED, "请求参数校验失败", detail)


@app.exception_handler(StarletteHTTPException)
async def handle_http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    code = ErrCode.NOT_FOUND if exc.status_code == 404 else ErrCode.BAD_REQUEST
    return _error(exc.status_code, code, str(exc.detail))


@app.exception_handler(Exception)
async def handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("未捕获异常", extra={"path": request.url.path})
    return _error(500, ErrCode.INTERNAL, "服务器内部错误，请稍后重试")


# ---------------- 中间件（后添加的在外层） ----------------
app.add_middleware(RequestContextMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-Id", "Content-Disposition"],
)


# ---------------- 路由 ----------------
app.include_router(api_router, prefix=settings.api_prefix)


@app.get("/", include_in_schema=False)
def index():
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "api": settings.api_prefix,
    }
