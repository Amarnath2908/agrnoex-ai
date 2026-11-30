"""
AgriGuard AI — SQLAlchemy ORM Models
"""
from sqlalchemy import (
    Column, String, Float, Integer, Boolean, DateTime, Text,
    ForeignKey, JSON, Enum as SAEnum
)
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from app.database.session import Base
from datetime import datetime, timezone
import uuid
import enum


def utcnow():
    return datetime.now(timezone.utc)


class UserRole(str, enum.Enum):
    farmer = "farmer"
    agronomist = "agronomist"
    admin = "admin"


class SeverityLevel(str, enum.Enum):
    none = "none"
    low = "low"
    moderate = "moderate"
    high = "high"
    critical = "critical"


class Farmer(Base):
    __tablename__ = "farmers"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String, unique=True, nullable=False, index=True)
    phone = Column(String, nullable=True)
    name = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(SAEnum(UserRole), default=UserRole.farmer)

    # Location (district-level only for privacy)
    district = Column(String, nullable=True)
    state = Column(String, nullable=True)
    country = Column(String, default="India")
    lat_approx = Column(Float, nullable=True)   # ±0.1° truncated
    lon_approx = Column(Float, nullable=True)

    # Preferences
    preferred_language = Column(String, default="en")
    consent_given = Column(Boolean, default=False)
    consent_timestamp = Column(DateTime, nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
    last_login = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)

    # Relationships
    scans = relationship("Scan", back_populates="farmer", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="farmer", cascade="all, delete-orphan")


class Scan(Base):
    __tablename__ = "scans"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    farmer_id = Column(String, ForeignKey("farmers.id"), nullable=False, index=True)

    # Input
    image_path = Column(String, nullable=False)
    lat = Column(Float, nullable=True)
    lon = Column(Float, nullable=True)
    crop_type = Column(String, nullable=True)

    # Gatekeeper
    is_valid_leaf = Column(Boolean, default=True)
    gatekeeper_confidence = Column(Float, nullable=True)

    # Classification
    disease_class = Column(String, nullable=True)
    disease_name = Column(String, nullable=True)
    classification_confidence = Column(Float, nullable=True)
    uncertainty_score = Column(Float, nullable=True)

    # Segmentation
    severity_pct = Column(Float, nullable=True)
    severity_level = Column(SAEnum(SeverityLevel), nullable=True)
    segmentation_mask_path = Column(String, nullable=True)

    # Forecast
    spread_probability_7d = Column(Float, nullable=True)
    spread_probability_14d = Column(Float, nullable=True)
    forecast_data = Column(JSON, nullable=True)    # daily values + CI bands

    # Yield
    yield_loss_pct = Column(Float, nullable=True)
    yield_loss_if_untreated_pct = Column(Float, nullable=True)

    # Location data fetched
    weather_data = Column(JSON, nullable=True)
    soil_data = Column(JSON, nullable=True)

    # Advisory
    advisory_text = Column(Text, nullable=True)
    advisory_citations = Column(JSON, nullable=True)
    advisory_audio_path = Column(String, nullable=True)
    advisory_language = Column(String, default="en")

    # Fusion output
    fusion_score = Column(Float, nullable=True)

    # Human verification
    verified_by_farmer = Column(Boolean, default=False)
    verified_at = Column(DateTime, nullable=True)
    farmer_feedback = Column(Text, nullable=True)
    treatment_applied = Column(Boolean, nullable=True)
    treatment_outcome = Column(Text, nullable=True)

    # Full pipeline result (JSON snapshot)
    full_result = Column(JSON, nullable=True)

    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    # Relationships
    farmer = relationship("Farmer", back_populates="scans")


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    farmer_id = Column(String, ForeignKey("farmers.id"), nullable=False, index=True)

    alert_type = Column(String, nullable=False)  # "weather_risk", "spread_forecast", "followup"
    title = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    severity = Column(SAEnum(SeverityLevel), default=SeverityLevel.low)

    is_read = Column(Boolean, default=False)
    is_sent = Column(Boolean, default=False)

    related_scan_id = Column(String, ForeignKey("scans.id"), nullable=True)
    related_scan = relationship("Scan")

    created_at = Column(DateTime, default=utcnow)
    read_at = Column(DateTime, nullable=True)

    farmer = relationship("Farmer", back_populates="alerts")


class RegionalReport(Base):
    """Anonymized district-level aggregation for outbreak heatmap."""
    __tablename__ = "regional_reports"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    district = Column(String, nullable=False, index=True)
    state = Column(String, nullable=False)
    lat_center = Column(Float, nullable=False)
    lon_center = Column(Float, nullable=False)

    disease_class = Column(String, nullable=False)
    scan_count = Column(Integer, default=1)
    avg_severity_pct = Column(Float, nullable=True)
    max_severity_pct = Column(Float, nullable=True)
    avg_spread_7d = Column(Float, nullable=True)

    report_date = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
