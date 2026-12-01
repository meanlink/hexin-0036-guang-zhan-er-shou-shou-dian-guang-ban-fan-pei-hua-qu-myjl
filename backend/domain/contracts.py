from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Detent = Literal[0, 45, 90, 135, 180, 225, 270, 315]
Pixel = Annotated[float, Field(ge=0, le=4095)]


class StrictInput(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, str_strip_whitespace=True)


class Exposure(StrictInput):
    distance_mm: int = Field(ge=100, le=5000)
    cell_mm: int = Field(ge=5, le=100)
    pixels: list[Pixel] = Field(min_length=81, max_length=81)


class BaselineInput(Exposure):
    profile_id: int = Field(ge=1)


class CandidateInput(Exposure):
    detent_deg: Detent


class TrialInput(StrictInput):
    spare_id: int = Field(ge=1)
    baseline_id: int = Field(ge=1)


class LampInput(StrictInput):
    asset_code: str = Field(pattern=r"^[A-Z][A-Z0-9-]{2,29}$")
    seat_diameter_mm: float = Field(ge=8, le=100)
    well_depth_mm: float = Field(ge=1, le=40)


class SpareInput(StrictInput):
    serial: str = Field(pattern=r"^[A-Z][A-Z0-9-]{2,29}$")
    kind: Literal["reflector", "baffle"]
    seat_diameter_mm: float = Field(ge=8, le=100)
    depth_mm: float = Field(ge=0.5, le=40)


class ReferenceInput(Exposure):
    reference: str = Field(pattern=r"^[A-Z][A-Z0-9-]{2,29}$")
    anchor: Literal["core", "halo", "leak"]
