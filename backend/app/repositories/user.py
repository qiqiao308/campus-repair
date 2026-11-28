"""用户与维修人员数据访问。"""
from __future__ import annotations

from typing import Sequence

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.user import RefreshToken, RepairStaff, User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    model = User

    def get_by_username(self, username: str) -> User | None:
        return self.db.scalar(select(User).where(User.username == username))

    def list(
        self, *, role: str | None = None, keyword: str | None = None, status: str | None = None,
        page: int = 1, size: int = 10,
    ) -> tuple[Sequence[User], int]:
        stmt = select(User)
        if role:
            stmt = stmt.where(User.role == role)
        if status:
            stmt = stmt.where(User.status == status)
        if keyword:
            like = f"%{keyword}%"
            stmt = stmt.where(
                or_(User.username.like(like), User.real_name.like(like), User.phone.like(like))
            )
        stmt = stmt.order_by(User.id.desc())
        return self.paginate(stmt, page, size)

    def count_by_role(self, role: str) -> int:
        return self.db.scalar(select(func.count()).select_from(User).where(User.role == role)) or 0


class StaffRepository(BaseRepository[RepairStaff]):
    model = RepairStaff

    def get_by_user(self, user_id: int) -> RepairStaff | None:
        return self.db.scalar(
            select(RepairStaff).options(joinedload(RepairStaff.user)).where(RepairStaff.user_id == user_id)
        )

    def list(self, *, status: str | None = None) -> list[RepairStaff]:
        stmt = select(RepairStaff).options(joinedload(RepairStaff.user)).join(User, User.id == RepairStaff.user_id)
        if status:
            stmt = stmt.where(RepairStaff.work_status == status)
        return list(self.db.scalars(stmt.order_by(RepairStaff.id)).unique().all())


class RefreshTokenRepository(BaseRepository[RefreshToken]):
    model = RefreshToken

    def get_by_hash(self, token_hash: str) -> RefreshToken | None:
        return self.db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))

    def revoke(self, token: RefreshToken) -> None:
        from app.models.base import now

        token.revoked_at = now()
