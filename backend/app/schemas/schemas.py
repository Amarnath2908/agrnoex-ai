"""
AgriGuard AI — Pydantic Schemas
"""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


# ─── Auth Schemas ─────────────────────────────────────────────────────────────

class FarmerRegister(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6)
    phone: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    preferred_language: str = "en"
    consent_given: bool = False


class FarmerLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    farmer_id: str
    name: str
    preferred_language: str


class FarmerProfile(BaseModel):
    id: str
    name: str
    email: str
    phone: Optional[str]
    district: Optional[str]
    state: Optional[str]
    preferred_language: str
    consent_given: bool
    created_at: datetime
    scan_count: int = 0

    class Config:
        from_attributes = True


# ─── Scan Schemas ─────────────────────────────────────────────────────────────

class ScanRequest(BaseModel):
    lat: Optional[float] = None
    lon: Optional[float] = None
    crop_type: Optional[str] = None
    language: str = "en"


class GatekeeperResult(BaseModel):
    is_valid_leaf: bool
    confidence: float
    reason: Optional[str] = None


class SegmentationResult(BaseModel):
    severity_pct: float
    severity_level: str
    mask_url: Optional[str] = None


class ClassificationResult(BaseModel):
    disease_class: str
    disease_name: str
    crop: str
    confidence: float
    uncertainty: float
    top_predictions: List[Dict[str, Any]]


class ForecastPoint(BaseModel):
    day: int
    spread_probability: float
    lower_ci: float
    upper_ci: float


class ForecastResult(BaseModel):
    spread_7d: float
    spread_14d: float
    daily_forecast: List[ForecastPoint]
    weather_summary: Dict[str, Any]


class YieldResult(BaseModel):
    yield_loss_now_pct: float
    yield_loss_if_untreated_pct: float
    days_to_critical: Optional[int]
    economic_impact_estimate: Optional[str]


class AdvisoryResult(BaseModel):
    text: str
    citations: List[str]
    language: str
    audio_base64: Optional[str] = None
    treat_now: bool
    urgency_level: str  # "monitor", "treat_soon", "treat_now"


class FusionScore(BaseModel):
    composite_risk: float
    risk_label: str  # "low", "moderate", "high", "critical"
    factors: Dict[str, float]


class FullScanResult(BaseModel):
    scan_id: str
    gatekeeper: GatekeeperResult
    segmentation: Optional[SegmentationResult]
    classification: Optional[ClassificationResult]
    forecast: Optional[ForecastResult]
    yield_estimate: Optional[YieldResult]
    advisory: Optional[AdvisoryResult]
    fusion: Optional[FusionScore]
    verification_message: str
    created_at: datetime


# ─── History Schemas ──────────────────────────────────────────────────────────

class ScanHistoryItem(BaseModel):
    scan_id: str
    disease_name: Optional[str]
    severity_pct: Optional[float]
    severity_level: Optional[str]
    spread_7d: Optional[float]
    yield_loss_pct: Optional[float]
    verified: bool
    treatment_applied: Optional[bool]
    created_at: datetime

    class Config:
        from_attributes = True


class SeverityTimelinePoint(BaseModel):
    date: datetime
    severity_pct: float
    disease_name: str


# ─── Alert Schemas ────────────────────────────────────────────────────────────

class AlertResponse(BaseModel):
    id: str
    alert_type: str
    title: str
    message: str
    severity: str
    is_read: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ─── Insights Schemas ─────────────────────────────────────────────────────────

class HeatmapPoint(BaseModel):
    district: str
    state: str
    lat: float
    lon: float
    disease_class: str
    scan_count: int
    avg_severity: float
    risk_level: str


class RegionalInsights(BaseModel):
    heatmap: List[HeatmapPoint]
    top_diseases: List[Dict[str, Any]]
    state_summary: List[Dict[str, Any]]
