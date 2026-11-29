from fastapi import APIRouter

from app.controllers import telemetry_controller

router = APIRouter()

router.add_api_route(
    "/api/v1/telemetry",
    telemetry_controller.add_telemetry,
    methods=["POST"],
    status_code=201,
)
