from fastapi import APIRouter, HTTPException

from backend.schemas.cargo import CargoResponse
from backend.services.cargo_service import (
    get_cargo_type,
    get_cargo_types,
)


router = APIRouter(
    prefix="/api/cargo",
    tags=["Cargo"],
)


@router.get(
    "/",
    response_model=list[CargoResponse],
    summary="Get all cargo types",
)
def list_cargo_types():
    return get_cargo_types()


@router.get(
    "/{cargo_type}",
    response_model=CargoResponse,
    summary="Get a cargo type",
)
def read_cargo_type(cargo_type: str):
    cargo = get_cargo_type(cargo_type)

    if cargo is None:
        raise HTTPException(
            status_code=404,
            detail=f"Cargo type '{cargo_type}' not found.",
        )

    return cargo
