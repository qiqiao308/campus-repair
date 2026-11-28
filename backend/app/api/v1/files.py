"""图片上传与访问接口。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.infrastructure.database import get_db
from app.models.user import User
from app.services import file_service

router = APIRouter(prefix="/files", tags=["附件"])


@router.post("", summary="上传图片")
async def upload(file: UploadFile = File(...), user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    settings = get_settings()
    limit = settings.max_upload_size_mb * 1024 * 1024
    content = await file.read(limit + 1)
    if len(content) > limit:
        raise AppError(f"图片大小不能超过 {settings.max_upload_size_mb}MB", status_code=400)
    return file_service.upload(db, user, content, file.content_type or "", file.filename or "image")


@router.get("/{file_id}", summary="获取图片（需登录且有权限）")
def download(file_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    attachment, path = file_service.get_for_user(db, file_id, user)
    return FileResponse(
        path,
        media_type=attachment.mime,
        headers={"Cache-Control": "private, max-age=86400"},
    )
