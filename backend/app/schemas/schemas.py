"""Pydantic istek ve yanıt şemaları."""
from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=120)
    password: str = Field(..., min_length=1, max_length=120)


class RegisterFarmerRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=5, max_length=140)
    password: str = Field(..., min_length=4, max_length=100)
    region_id: str = Field(..., min_length=2, max_length=32)
    cks_number: str = Field(..., min_length=4, max_length=64)
    cks_document_name: Optional[str] = Field(None, max_length=160)
    cks_document_data: Optional[str] = Field(None, max_length=2_200_000)
    auto_edevlet: bool = False


class FarmerVerifyRequest(BaseModel):
    decision: Literal["approve", "reject"]


class RecommendRequest(BaseModel):
    region_id: str
    area_decare: float = Field(..., gt=0, le=1_000_000)
    infra: Literal["all", "sera", "bahce", "tarla", "yem"] = "all"
    prev_product_id: Optional[str] = None
    temp_delta: float = Field(0.0, ge=0.0, le=5.0)
    rain_delta: float = Field(0.0, ge=-60.0, le=20.0)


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
