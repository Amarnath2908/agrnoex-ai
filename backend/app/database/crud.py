"""
AgriGuard AI — Database CRUD Operations
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from typing import Optional, List
from datetime import datetime, timezone
from app.database.models import Farmer, Scan, Alert, RegionalReport
from app.core.security import get_password_hash, verify_password
import math


# ─── Farmer CRUD ─────────────────────────────────────────────────────────────

async def get_farmer_by_email(db: AsyncSession, email: str) -> Optional[Farmer]:
    clean_email = (email or "").strip().lower()
    result = await db.execute(select(Farmer).where(func.lower(Farmer.email) == clean_email))
    return result.scalar_one_or_none()


async def get_farmer_by_id(db: AsyncSession, farmer_id: str) -> Optional[Farmer]:
    result = await db.execute(select(Farmer).where(Farmer.id == farmer_id))
    return result.scalar_one_or_none()


async def create_farmer(db: AsyncSession, **kwargs) -> Farmer:
    password = kwargs.pop("password", "")
    farmer = Farmer(
        hashed_password=get_password_hash(password),
        **kwargs,
    )
    db.add(farmer)
    await db.flush()
    return farmer


async def authenticate_farmer(db: AsyncSession, email: str, password: str) -> Optional[Farmer]:
    farmer = await get_farmer_by_email(db, email)
    if not farmer or not verify_password(password, farmer.hashed_password):
        return None
    return farmer


async def update_farmer_login(db: AsyncSession, farmer: Farmer):
    farmer.last_login = datetime.now(timezone.utc)
    db.add(farmer)


async def get_scan_count(db: AsyncSession, farmer_id: str) -> int:
    result = await db.execute(
        select(func.count(Scan.id)).where(Scan.farmer_id == farmer_id)
    )
    return result.scalar() or 0


# ─── Scan CRUD ────────────────────────────────────────────────────────────────

async def create_scan(db: AsyncSession, farmer_id: str, pipeline_result: dict, image_path: str, lat=None, lon=None, crop_type=None, language="en") -> Scan:
    seg = pipeline_result.get("segmentation", {})
    clf = pipeline_result.get("classification", {})
    forecast = pipeline_result.get("forecast", {})
    yield_est = pipeline_result.get("yield_estimate", {})
    advisory = pipeline_result.get("advisory", {})
    fusion = pipeline_result.get("fusion", {})
    gate = pipeline_result.get("gatekeeper", {})

    # Truncate GPS to 1 decimal place (~11km grid) for privacy
    lat_approx = round(lat, 1) if lat is not None else None
    lon_approx = round(lon, 1) if lon is not None else None

    scan = Scan(
        farmer_id=farmer_id,
        image_path=image_path,
        lat=lat_approx,
        lon=lon_approx,
        crop_type=crop_type,
        is_valid_leaf=gate.get("is_valid_leaf", True),
        gatekeeper_confidence=gate.get("confidence"),
        disease_class=clf.get("disease_class"),
        disease_name=clf.get("disease_name"),
        classification_confidence=clf.get("confidence"),
        uncertainty_score=clf.get("uncertainty"),
        severity_pct=seg.get("severity_pct"),
        severity_level=seg.get("severity_level"),
        spread_probability_7d=forecast.get("spread_7d"),
        spread_probability_14d=forecast.get("spread_14d"),
        forecast_data=forecast.get("daily_forecast"),
        yield_loss_pct=yield_est.get("yield_loss_now_pct"),
        yield_loss_if_untreated_pct=yield_est.get("yield_loss_if_untreated_pct"),
        weather_data=pipeline_result.get("weather"),
        soil_data=pipeline_result.get("soil"),
        advisory_text=advisory.get("text"),
        advisory_citations=advisory.get("citations"),
        advisory_language=language,
        fusion_score=fusion.get("composite_risk"),
        full_result=pipeline_result,
    )
    db.add(scan)
    await db.flush()

    # Update regional report (anonymized aggregation)
    if lat_approx and lon_approx and clf.get("disease_class"):
        await _upsert_regional_report(db, lat_approx, lon_approx, clf, seg)

    return scan


async def _upsert_regional_report(db, lat, lon, clf, seg):
    """Upsert anonymized district-level aggregation."""
    try:
        disease_class = clf.get("disease_class", "unknown")
        # Group by 1° grid cells (very approximate district-level)
        lat_grid = round(lat)
        lon_grid = round(lon)

        result = await db.execute(
            select(RegionalReport).where(
                RegionalReport.lat_center == lat_grid,
                RegionalReport.lon_center == lon_grid,
                RegionalReport.disease_class == disease_class,
            )
        )
        existing = result.scalar_one_or_none()

        sev = seg.get("severity_pct", 0)
        if existing:
            # Running average
            n = existing.scan_count
            existing.scan_count = n + 1
            existing.avg_severity_pct = ((existing.avg_severity_pct or 0) * n + sev) / (n + 1)
            existing.max_severity_pct = max(existing.max_severity_pct or 0, sev)
            existing.updated_at = datetime.now(timezone.utc)
            db.add(existing)
        else:
            rr = RegionalReport(
                district=f"{lat_grid}°N, {lon_grid}°E",
                state="India",
                lat_center=float(lat_grid),
                lon_center=float(lon_grid),
                disease_class=disease_class,
                scan_count=1,
                avg_severity_pct=sev,
                max_severity_pct=sev,
            )
            db.add(rr)
    except Exception:
        pass  # Regional report failures shouldn't break scan save


async def get_scan_history(db: AsyncSession, farmer_id: str, limit: int = 50) -> List[Scan]:
    result = await db.execute(
        select(Scan)
        .where(Scan.farmer_id == farmer_id)
        .order_by(desc(Scan.created_at))
        .limit(limit)
    )
    return result.scalars().all()


async def get_scan_by_id(db: AsyncSession, scan_id: str) -> Optional[Scan]:
    result = await db.execute(select(Scan).where(Scan.id == scan_id))
    return result.scalar_one_or_none()


async def get_regional_heatmap(db: AsyncSession) -> List[RegionalReport]:
    result = await db.execute(
        select(RegionalReport).order_by(desc(RegionalReport.scan_count)).limit(200)
    )
    return result.scalars().all()


async def get_alerts(db: AsyncSession, farmer_id: str) -> List[Alert]:
    result = await db.execute(
        select(Alert)
        .where(Alert.farmer_id == farmer_id)
        .order_by(desc(Alert.created_at))
        .limit(50)
    )
    return result.scalars().all()


async def mark_alert_read(db: AsyncSession, alert_id: str, farmer_id: str):
    result = await db.execute(
        select(Alert).where(Alert.id == alert_id, Alert.farmer_id == farmer_id)
    )
    alert = result.scalar_one_or_none()
    if alert:
        alert.is_read = True
        alert.read_at = datetime.now(timezone.utc)
        db.add(alert)
