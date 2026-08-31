from typing import Optional

from pydantic import BaseModel, Field


class PortCreate(BaseModel):
    port_name: str = Field(..., min_length=1)
    country: str = Field(..., min_length=1)
    role: str = Field(..., min_length=1)

    max_draft_m: Optional[float] = Field(None, gt=0)
    max_loa_m: Optional[float] = Field(None, gt=0)
    max_beam_m: Optional[float] = Field(None, gt=0)

    handling_rate_tpd: Optional[float] = Field(None, gt=0)
    congestion_index: float = Field(0, ge=0)


class PortResponse(PortCreate):
    port_id: int