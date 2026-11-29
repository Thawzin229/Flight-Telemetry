import asyncio
import json
import logging

from fastapi import Depends, HTTPException, Request
from pydantic import ValidationError

from app.auth.verify import verify_request
from app.models.telemetry import Batch

log = logging.getLogger("telemetry")


async def add_telemetry(
    request: Request, client_id: str = Depends(verify_request) #auth runs before the handler.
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
            log.warning("validation failed client=%s errors=%d", client_id, len(problems))
        raise HTTPException(status_code=422, detail=problems)

    store = request.app.state.store
    added, duplicates = await asyncio.to_thread(store.add_all, batch.records)
    log.info(
    "telemetry ingested client=%s received=%d inserted=%d duplicates=%d",
    client_id, len(batch.records), added, duplicates,
    )

    return {
        "received": len(batch.records),
        "inserted": added,
        "duplicates": duplicates,
    }
