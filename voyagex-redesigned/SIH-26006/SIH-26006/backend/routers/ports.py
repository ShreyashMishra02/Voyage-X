from fastapi import APIRouter, HTTPException

from backend.schemas.port import PortCreate, PortResponse
from backend.services.port_service import (
    create_port,
    get_all_ports,
    get_port,
)


router = APIRouter(
    prefix="/api/ports",
    tags=["Ports"],
)


@router.post(
    "/",
    response_model=PortResponse,
)
def create(data: PortCreate):
    return create_port(data)


@router.get(
    "/",
    response_model=list[PortResponse],
)
def get_all():
    return get_all_ports()


@router.get(
    "/{port_id}",
    response_model=PortResponse,
)
def get_one(port_id: int):

    result = get_port(port_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Port not found",
        )

    return result