from pydantic import BaseModel, Field


class CargoResponse(BaseModel):
    cargo_type: str
    stowage_factor_m3_per_ton: float = Field(..., gt=0)
    density_class: str
    rate_index: float