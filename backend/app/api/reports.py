"""Report schedule CRUD + manual 'send now'."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.report_schedule import ReportSchedule
from app.models.user import User, UserRole
from app.reports.date_rules import AVAILABLE_RULES
from app.reports.scheduler import remove_schedule, run_report_job, sync_schedule
from app.schemas.reports import ReportScheduleIn, ReportScheduleOut

router = APIRouter(prefix="/api/reports", tags=["reports"])


def _to_out(row: ReportSchedule) -> ReportScheduleOut:
    return ReportScheduleOut(
        id=row.id,
        name=row.name,
        metric=row.metric,
        date_rule=row.date_rule,
        recipients=[r.strip() for r in row.recipients.split(",") if r.strip()],
        cadence=row.cadence,
        day_of_month=row.day_of_month,
        hour=row.hour,
        is_active=row.is_active,
    )


async def _get_owned(db: AsyncSession, user: User, schedule_id: int) -> ReportSchedule:
    row = await db.get(ReportSchedule, schedule_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Schedule not found")
    if row.owner_id != user.id and user.role != UserRole.admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your schedule")
    return row


@router.get("/date-rules", response_model=list[str])
async def date_rules(_user: User = Depends(get_current_user)) -> list[str]:
    return AVAILABLE_RULES


@router.get("/schedules", response_model=list[ReportScheduleOut])
async def list_schedules(
    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)
) -> list[ReportScheduleOut]:
    stmt = select(ReportSchedule).order_by(ReportSchedule.id)
    if user.role != UserRole.admin:
        stmt = stmt.where(ReportSchedule.owner_id == user.id)
    rows = (await db.execute(stmt)).scalars().all()
    return [_to_out(r) for r in rows]


@router.post("/schedules", response_model=ReportScheduleOut, status_code=status.HTTP_201_CREATED)
async def create_schedule(
    payload: ReportScheduleIn,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ReportScheduleOut:
    row = ReportSchedule(
        owner_id=user.id,
        name=payload.name,
        metric=payload.metric,
        date_rule=payload.date_rule,
        recipients=",".join(payload.recipients),
        cadence=payload.cadence,
        day_of_month=payload.day_of_month,
        hour=payload.hour,
        is_active=payload.is_active,
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    sync_schedule(row)
    return _to_out(row)


@router.put("/schedules/{schedule_id}", response_model=ReportScheduleOut)
async def update_schedule(
    schedule_id: int,
    payload: ReportScheduleIn,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ReportScheduleOut:
    row = await _get_owned(db, user, schedule_id)
    row.name = payload.name
    row.metric = payload.metric
    row.date_rule = payload.date_rule
    row.recipients = ",".join(payload.recipients)
    row.cadence = payload.cadence
    row.day_of_month = payload.day_of_month
    row.hour = payload.hour
    row.is_active = payload.is_active
    await db.commit()
    await db.refresh(row)
    sync_schedule(row)
    return _to_out(row)


@router.delete("/schedules/{schedule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_schedule(
    schedule_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    row = await _get_owned(db, user, schedule_id)
    await db.delete(row)
    await db.commit()
    remove_schedule(schedule_id)


@router.post("/schedules/{schedule_id}/send-now", status_code=status.HTTP_202_ACCEPTED)
async def send_now(
    schedule_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict[str, str]:
    row = await _get_owned(db, user, schedule_id)
    try:
        await run_report_job(row.id)
    except Exception as exc:  # noqa: BLE001 - surface the failure to the caller
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Failed to send report: {exc}"
        )
    return {"status": "sent"}
