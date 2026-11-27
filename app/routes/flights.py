import asyncio
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Query, Request

from app.auth.signing import parse_timestamp

router = APIRouter()


@router.get("/api/v1/flights/{flight_id}/state")
async def get_state(flight_id: str, request: Request) -> dict:
    store = request.app.state.store
    row = await asyncio.to_thread(store.latest, flight_id)

    if row is None:
        raise HTTPException(status_code=404, detail="Flight not found")

    recorded_at = datetime.fromisoformat(row["recorded_at"])
    age = (datetime.now(timezone.utc) - recorded_at).total_seconds()
    row["age_seconds"] = round(max(0.0, age), 1)
    row["stale"] = age > request.app.state.settings.stale_after_seconds
    return row


@router.get("/api/v1/flights/{flight_id}/telemetry")
async def get_history(
    flight_id: str,
    request: Request,
    from_at: str | None = Query(default=None, alias="from"),
    to_at: str | None = Query(default=None, alias="to"),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> dict:
    try:
        start = parse_timestamp(from_at) if from_at else None
        end = parse_timestamp(to_at) if to_at else None
    except (ValueError, OverflowError):
        raise HTTPException(status_code=422, detail="Bad from or to timestamp")

    if start and end and start > end:
        raise HTTPException(status_code=422, detail="from must be before to")

    store = request.app.state.store
    rows = await asyncio.to_thread(
        store.history,
        flight_id,
        start.isoformat() if start else None,
        end.isoformat() if end else None,
        limit,
        offset,
    )

    return {"flight_id": flight_id, "count": len(rows), "records": rows}
