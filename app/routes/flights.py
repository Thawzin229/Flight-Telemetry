from fastapi import APIRouter

from app.controllers import flights_controller

router = APIRouter()

router.add_api_route(
    "/api/v1/flights/{flight_id}/state",
    flights_controller.get_state,
    methods=["GET"],
)

router.add_api_route(
    "/api/v1/flights/{flight_id}/telemetry",
    flights_controller.get_history,
    methods=["GET"],
)
