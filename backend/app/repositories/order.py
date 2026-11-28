"""工单数据访问。"""
from __future__ import annotations

from datetime import datetime
from typing import Sequence

from sqlalchemy import Select, and_, func, or_, select
from sqlalchemy.orm import Session

from app.core.enums import OrderStatus
from app.models.order import Complaint, RepairEvaluation, RepairOrder, RepairOrderLog, RepairRecord
from app.repositories.base import BaseRepository


class OrderRepository(BaseRepository[RepairOrder]):
    model = RepairOrder

    def build_query(
        self, *, user_id: int | None = None, staff_id: int | None = None,
        statuses: Sequence[str] | None = None, status: str | None = None,
        keyword: str | None = None, category: str | None = None,
        urgency: str | None = None, date_from: datetime | None = None,
        date_to: datetime | None = None, exclude_statuses: Sequence[str] | None = None,
    ) -> Select:
        stmt = select(RepairOrder)
        if user_id:
            stmt = stmt.where(RepairOrder.user_id == user_id)
        if staff_id:
            stmt = stmt.where(RepairOrder.repair_staff_id == staff_id)
        if status:
            stmt = stmt.where(RepairOrder.status == status)
        if statuses:
            stmt = stmt.where(RepairOrder.status.in_(list(statuses)))
        if exclude_statuses:
            stmt = stmt.where(RepairOrder.status.notin_(list(exclude_statuses)))
        if category:
            stmt = stmt.where(RepairOrder.fault_category == category)
        if urgency:
            stmt = stmt.where(RepairOrder.urgency == urgency)
        if keyword:
            like = f"%{keyword}%"
            stmt = stmt.where(
                or_(
                    RepairOrder.order_no.like(like),
                    RepairOrder.fault_description.like(like),
                    RepairOrder.building.like(like),
                    RepairOrder.room.like(like),
                )
            )
        if date_from:
            stmt = stmt.where(RepairOrder.submit_time >= date_from)
        if date_to:
            stmt = stmt.where(RepairOrder.submit_time <= date_to)
        return stmt

    def list(self, stmt: Select, page: int, size: int) -> tuple[Sequence[RepairOrder], int]:
        stmt = stmt.order_by(RepairOrder.id.desc())
        return self.paginate(stmt, page, size)

    def get_many(self, ids: Sequence[int]) -> list[RepairOrder]:
        if not ids:
            return []
        return list(self.db.scalars(select(RepairOrder).where(RepairOrder.id.in_(ids))).all())

    def get_by_no(self, order_no: str) -> RepairOrder | None:
        return self.db.scalar(select(RepairOrder).where(RepairOrder.order_no == order_no))

    def records(self, order_id: int) -> list[RepairRecord]:
        return list(
            self.db.scalars(
                select(RepairRecord).where(RepairRecord.order_id == order_id).order_by(RepairRecord.id)
            ).all()
        )

    def logs(self, order_id: int) -> list[RepairOrderLog]:
        return list(
            self.db.scalars(
                select(RepairOrderLog)
                .where(RepairOrderLog.order_id == order_id)
                .order_by(RepairOrderLog.id)
            ).all()
        )

    def evaluation(self, order_id: int) -> RepairEvaluation | None:
        return self.db.scalar(select(RepairEvaluation).where(RepairEvaluation.order_id == order_id))

    def complaint(self, order_id: int) -> Complaint | None:
        return self.db.scalar(
            select(Complaint).where(Complaint.order_id == order_id).order_by(Complaint.id.desc())
        )

    # ---------- 统计 ----------
    def count_status(self, statuses: Sequence[str], since: datetime | None = None,
                     until: datetime | None = None) -> int:
        stmt = select(func.count()).select_from(RepairOrder).where(RepairOrder.status.in_(list(statuses)))
        if since:
            stmt = stmt.where(RepairOrder.submit_time >= since)
        if until:
            stmt = stmt.where(RepairOrder.submit_time < until)
        return self.db.scalar(stmt) or 0

    def count_all(self, since: datetime | None = None, until: datetime | None = None) -> int:
        stmt = select(func.count()).select_from(RepairOrder)
        if since:
            stmt = stmt.where(RepairOrder.submit_time >= since)
        if until:
            stmt = stmt.where(RepairOrder.submit_time < until)
        return self.db.scalar(stmt) or 0

    def avg_finish_hours(self, since: datetime | None = None) -> float:
        stmt = select(RepairOrder.submit_time, RepairOrder.finish_time).where(
            RepairOrder.status == OrderStatus.COMPLETED.value, RepairOrder.finish_time.is_not(None)
        )
        if since:
            stmt = stmt.where(RepairOrder.submit_time >= since)
        diffs = [
            (finish - submit).total_seconds() / 3600
            for submit, finish in self.db.execute(stmt).all()
            if submit and finish and finish >= submit
        ]
        return round(sum(diffs) / len(diffs), 1) if diffs else 0.0

    def daily_counts(self, start: datetime, end: datetime) -> tuple[dict[str, int], dict[str, int]]:
        created = self.db.execute(
            select(func.date(RepairOrder.submit_time), func.count())
            .where(RepairOrder.submit_time >= start, RepairOrder.submit_time < end)
            .group_by(func.date(RepairOrder.submit_time))
        ).all()
        finished = self.db.execute(
            select(func.date(RepairOrder.finish_time), func.count())
            .where(RepairOrder.finish_time >= start, RepairOrder.finish_time < end,
                   RepairOrder.status == OrderStatus.COMPLETED.value)
            .group_by(func.date(RepairOrder.finish_time))
        ).all()
        return (
            {str(day): count for day, count in created},
            {str(day): count for day, count in finished},
        )

    def fault_distribution(self, since: datetime | None = None) -> list[tuple[str, int]]:
        stmt = select(RepairOrder.fault_category, func.count()).group_by(RepairOrder.fault_category)
        if since:
            stmt = stmt.where(RepairOrder.submit_time >= since)
        return [(name, count) for name, count in self.db.execute(stmt.order_by(func.count().desc())).all()]

    def staff_workload(self, since: datetime | None = None) -> list[tuple[int, int, int]]:
        """返回 [(staff_id, 完成数, 进行中数)]。"""
        done_stmt = (
            select(RepairOrder.repair_staff_id, func.count())
            .where(RepairOrder.status == OrderStatus.COMPLETED.value, RepairOrder.repair_staff_id.is_not(None))
            .group_by(RepairOrder.repair_staff_id)
        )
        if since:
            done_stmt = done_stmt.where(RepairOrder.finish_time >= since)
        active_stmt = (
            select(RepairOrder.repair_staff_id, func.count())
            .where(
                RepairOrder.status.in_([
                    OrderStatus.PENDING_ACCEPT.value,
                    OrderStatus.PROCESSING.value,
                    OrderStatus.PENDING_CONFIRM.value,
                ]),
                RepairOrder.repair_staff_id.is_not(None),
            )
            .group_by(RepairOrder.repair_staff_id)
        )
        done = {sid: count for sid, count in self.db.execute(done_stmt).all()}
        active = {sid: count for sid, count in self.db.execute(active_stmt).all()}
        ids = set(done) | set(active)
        return [(sid, done.get(sid, 0), active.get(sid, 0)) for sid in ids]

    def open_complaints(self) -> int:
        return self.db.scalar(select(func.count()).select_from(Complaint).where(Complaint.status == "open")) or 0


class ComplaintRepository(BaseRepository[Complaint]):
    model = Complaint

    def list(self, *, status: str | None = None, page: int = 1, size: int = 10):
        stmt = select(Complaint)
        if status:
            stmt = stmt.where(Complaint.status == status)
        stmt = stmt.order_by(Complaint.id.desc())
        return self.paginate(stmt, page, size)
