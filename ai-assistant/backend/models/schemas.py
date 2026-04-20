from pydantic import BaseModel, Field
from typing import List


class Coordinate(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lon: float = Field(..., ge=-180, le=180)


class RouteRequest(BaseModel):
    origin: Coordinate
    destination: Coordinate
    preference: str = Field("eco", description="eco | fastest | balanced")


class RouteStep(BaseModel):
    instruction: str
    distance_m: float
    duration_s: float


class RouteResponse(BaseModel):
    polyline: List[Coordinate]
    steps: List[RouteStep]
    distance_m: float
    duration_s: float
    estimated_co2_g: float


class PersonalizationProfile(BaseModel):
    user_id: str
    avoids_tolls: bool = False
    prefers_quiet_routes: bool = False
    prefers_low_emission: bool = True


