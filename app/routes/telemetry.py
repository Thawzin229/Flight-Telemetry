import asyncio
import json

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import ValidationError

from app.auth.verify import verify_request
from app.models.telemetry import Batch

router = APIRouter()


@router.post("/api/v1/telemetry", status_code=201)
async def add_telemetry(
    request: Request, client_id: str = Depends(verify_request)
) -> dict:
    body = await request.body()

    try:
        data = json.loads(body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(status_code=422, detail="Body must be JSON")

    try:
        batch = Batch.model_validate(data)
    except ValidationError as error:
        problems = []
        for item in error.errors():
            field = ".".join(str(part) for part in item["loc"])
            problems.append({"field": field, "message": item["msg"]})
        raise HTTPException(status_code=422, detail=problems)

    store = request.app.state.store
    added, duplicates = await asyncio.to_thread(store.add_all, batch.records)

    return {
        "received": len(batch.records),
        "inserted": added,
        "duplicates": duplicates,
    }
