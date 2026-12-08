"""Pydantic istek ve yanıt şemaları."""
from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=120)
    password: str = Field(..., min_length=1, max_length=120)


class SimulateRequest(BaseModel):
    region_id: str
    product_id: str
    area_decare: float = Field(..., gt=0, le=1_000_000)
    prev_product_id: Optional[str] = None
    temp_delta: float = Field(0.0, ge=0.0, le=5.0)
    rain_delta: float = Field(0.0, ge=-60.0, le=20.0)


class CreatePlanRequest(BaseModel):
    region_id: str
    product_id: str
    area_decare: float = Field(..., gt=0, le=1_000_000)
    season_year: int = Field(2027, ge=2025, le=2035)
    farmer_name: str = Field("Ahmet Yılmaz", min_length=1, max_length=80)
    role: Literal["farmer", "planner", "admin"] = "farmer"
    prev_product_id: Optional[str] = None
    swapped_from_product_id: Optional[str] = None
    temp_delta: float = Field(0.0, ge=0.0, le=5.0)
    rain_delta: float = Field(0.0, ge=-60.0, le=20.0)


class PlannerDecisionRequest(BaseModel):
    decision: Literal["approve", "reject"]
    note: Optional[str] = Field(None, max_length=240)


class CrisisToggleRequest(BaseModel):
    active: bool


class AdminRuleUpdateRequest(BaseModel):
    max_quota_decare: float = Field(..., gt=0, le=500_000)


class AdminRegionWaterUpdateRequest(BaseModel):
    annual_water_budget_m3: float = Field(..., gt=1_000_000, le=2_000_000_000)
