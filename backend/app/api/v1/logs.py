import csv
import io
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_admin
from app.schemas.log import AuthLogPage, AuthLogEntry, OnlineUserPage, OnlineUserEntry
from app.services.log_service import LogService
from app.utils.pagination import PaginationParams

router = APIRouter(prefix="/logs", tags=["日志"], dependencies=[Depends(get_current_admin)])

# Supported export windows → lookback duration
_EXPORT_RANGES = {
    "24h": timedelta(hours=24),
    "7d": timedelta(days=7),
    "30d": timedelta(days=30),
}

# Leading characters that spreadsheet apps interpret as a formula.
_CSV_FORMULA_TRIGGERS = ("=", "+", "-", "@", "\t", "\r")


def _csv_safe(value: str) -> str:
    """Neutralize CSV/formula injection.

    Auth-log fields (username, station IDs) originate from attacker-controlled
    RADIUS attributes; prefix any cell that starts with a formula trigger with a
    single quote so Excel/LibreOffice treat it as text, not a formula.
    """
    if value and value[0] in _CSV_FORMULA_TRIGGERS:
        return "'" + value
    return value


@router.get("/auth", response_model=AuthLogPage)
async def list_auth_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    username: str = Query("", description="按用户名筛选"),
    start_date: Optional[datetime] = Query(None, description="开始时间"),
    end_date: Optional[datetime] = Query(None, description="结束时间"),
    result: str = Query("", description="认证结果: Access-Accept / Access-Reject"),
    db: AsyncSession = Depends(get_db),
):
    service = LogService(db)
    pagination = PaginationParams(page, page_size)
    logs, total = await service.get_auth_logs(
        pagination, username, start_date, end_date, result
    )
    items = [AuthLogEntry.model_validate(log) for log in logs]
    return AuthLogPage(items=items, total=total, page=page, page_size=page_size)


@router.get("/auth/export")
async def export_auth_logs(
    range: str = Query("7d", description="导出时间范围: 24h / 7d / 30d"),
    db: AsyncSession = Depends(get_db),
):
    """Export authentication logs within the given window as a CSV download."""
    delta = _EXPORT_RANGES.get(range)
    if delta is None:
        raise HTTPException(status_code=400, detail="range 仅支持 24h / 7d / 30d")

    end = datetime.now(timezone.utc)
    start = end - delta

    service = LogService(db)
    rows = await service.get_auth_logs_for_export(start, end)

    buffer = io.StringIO()
    buffer.write("﻿")  # UTF-8 BOM so Excel renders Chinese correctly
    writer = csv.writer(buffer)
    writer.writerow(["认证时间(UTC)", "用户名", "认证结果", "主叫站ID", "被叫站ID"])
    for row in rows:
        authdate = ""
        if row.authdate is not None:
            authdate = row.authdate.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        writer.writerow([
            authdate,
            _csv_safe(row.username or ""),
            _csv_safe(row.reply or ""),
            _csv_safe(row.callingstationid or ""),
            _csv_safe(row.calledstationid or ""),
        ])

    filename = f"auth-logs-{range}-{end.strftime('%Y%m%d')}.csv"
    return Response(
        content=buffer.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/online", response_model=OnlineUserPage)
async def list_online_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    service = LogService(db)
    pagination = PaginationParams(page, page_size)
    users, total = await service.get_online_users(pagination)
    items = [OnlineUserEntry.model_validate(u) for u in users]
    return OnlineUserPage(items=items, total=total, page=page, page_size=page_size)
