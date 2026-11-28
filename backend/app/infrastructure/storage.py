"""本地文件存储：类型与大小校验、UUID 命名、按年月分目录。"""
from __future__ import annotations

import uuid
from datetime import datetime
from pathlib import Path

from app.core.config import get_settings
from app.core.exceptions import AppError, ErrCode

ALLOWED_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}

MAGIC_PREFIXES = {
    ".jpg": [b"\xff\xd8\xff"],
    ".png": [b"\x89PNG\r\n\x1a\n"],
    ".webp": [b"RIFF"],
}


def save_image(content: bytes, content_type: str) -> dict[str, str | int]:
    settings = get_settings()
    if content_type not in ALLOWED_TYPES:
        raise AppError("仅支持 JPG / PNG / WEBP 格式的图片", code=ErrCode.VALIDATION_FAILED, status_code=400)
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise AppError(
            f"图片大小不能超过 {settings.max_upload_size_mb}MB",
            code=ErrCode.VALIDATION_FAILED,
            status_code=400,
        )
    if not content:
        raise AppError("上传内容为空", code=ErrCode.VALIDATION_FAILED, status_code=400)

    ext = ALLOWED_TYPES[content_type]
    if not any(content.startswith(prefix) for prefix in MAGIC_PREFIXES[ext]):
        raise AppError("文件内容与扩展名不匹配", code=ErrCode.VALIDATION_FAILED, status_code=400)

    sub_dir = datetime.now().strftime("%Y%m")
    target_dir = settings.upload_path / sub_dir
    target_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}{ext}"
    target = target_dir / filename
    target.write_bytes(content)
    return {
        "relative_path": f"{sub_dir}/{filename}",
        "filename": filename,
        "size": len(content),
        "mime": content_type,
    }


def resolve_path(relative_path: str) -> Path:
    settings = get_settings()
    path = (settings.upload_path / relative_path).resolve()
    # 防止 ../ 路径穿越
    if settings.upload_path.resolve() not in path.parents:
        raise AppError("非法文件路径", status_code=400)
    return path
