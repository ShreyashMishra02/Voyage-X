from fastapi import APIRouter, HTTPException

from backend.schemas.vessels import VesselResponse
from backend.services.vessel_service import (
    get_vessel,
    get_vessels,
)


router = APIRouter(
    prefix="/api/vessels",
    tags=["Vessels"],
)


@router.get(
    "/",
    response_model=list[VesselResponse],
    summary="Get all vessel classes",
)
def list_vessels():
    return get_vessels()


@router.get(
    "/{vessel_type}",
    response_model=VesselResponse,
    summary="Get a vessel class",
)
def read_vessel(vessel_type: str):
    vessel = get_vessel(vessel_type)

    if vessel is None:
        raise HTTPException(
            status_code=404,
            detail=f"Vessel type '{vessel_type}' not found.",
        )

    return vessel
