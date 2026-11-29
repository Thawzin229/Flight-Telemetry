import json
import logging
import uuid

from fastapi import FastAPI, Request

from app.auth.nonce import NonceStore
from app.config import Settings
from app.db.store import Store
from app.routes import flights, telemetry

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("telemetry")

settings = Settings()

app = FastAPI(title="Flight Telemetry Gateway")
app.state.settings = settings
app.state.nonces = NonceStore(settings.nonce_ttl_seconds)
app.state.store = Store(settings.database_path)

app.include_router(telemetry.router)
app.include_router(flights.router)


@app.middleware("http")
async def add_request_id(request: Request, call_next):
    request_id = request.headers.get("X-Request-Id") or str(uuid.uuid4())
    response = await call_next(request) # call the next middleware or route handler
    response.headers["X-Request-Id"] = request_id # for logging and tracing purposes
    log.info(
        json.dumps(
            {
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
            }
        )
    )
    return response
