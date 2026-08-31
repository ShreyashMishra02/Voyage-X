from pydantic import BaseModel, Field


class VesselCreate(BaseModel):
    vessel_type: str = Field(..., min_length=1)
    capacity_dwt: float = Field(..., gt=0)
    draft_m: float = Field(..., gt=0)
    loa_m: float = Field(..., gt=0)
    beam_m: float = Field(..., gt=0)
    daily_cost_usd: float = Field(..., gt=0)
    grain_capacity_m3: float = Field(..., gt=0)


class VesselResponse(VesselCreate):
    pass
