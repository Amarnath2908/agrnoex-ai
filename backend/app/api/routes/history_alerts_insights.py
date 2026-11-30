"""
AgriGuard AI — History, Alerts, and Insights Routes
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from app.database.session import get_db
from app.database import crud
from app.api.deps import get_current_farmer
from app.schemas.schemas import ScanHistoryItem, AlertResponse, RegionalInsights, HeatmapPoint

# ─── History Router ───────────────────────────────────────────────────────────
router = APIRouter()

history_router = APIRouter()

@history_router.get("/", response_model=List[ScanHistoryItem])
async def get_history(
    db: AsyncSession = Depends(get_db),
    farmer=Depends(get_current_farmer),
):
    scans = await crud.get_scan_history(db, farmer.id, limit=100)
    return [
        ScanHistoryItem(
            scan_id=s.id,
            disease_name=s.disease_name,
            severity_pct=s.severity_pct,
            severity_level=s.severity_level.value if s.severity_level else None,
            spread_7d=s.spread_probability_7d,
            yield_loss_pct=s.yield_loss_pct,
            verified=s.verified_by_farmer,
            treatment_applied=s.treatment_applied,
            created_at=s.created_at,
        )
        for s in scans
    ]


@history_router.get("/timeline")
async def get_severity_timeline(
    db: AsyncSession = Depends(get_db),
    farmer=Depends(get_current_farmer),
):
    """Severity-over-time chart data."""
    scans = await crud.get_scan_history(db, farmer.id, limit=100)
    timeline = [
        {
            "date": s.created_at.isoformat(),
            "severity_pct": s.severity_pct or 0,
            "disease_name": s.disease_name or "Unknown",
            "scan_id": s.id,
        }
        for s in scans
        if s.severity_pct is not None
    ]
    return timeline[::-1]  # chronological


@history_router.post("/{scan_id}/verify")
async def verify_scan(
    scan_id: str,
    verified: bool = True,
    treatment_applied: bool = None,
    outcome: str = None,
    db: AsyncSession = Depends(get_db),
    farmer=Depends(get_current_farmer),
):
    """Allow farmer to confirm diagnosis and report treatment outcome."""
    from datetime import datetime, timezone
    scan = await crud.get_scan_by_id(db, scan_id)
    if not scan or scan.farmer_id != farmer.id:
        raise HTTPException(404, "Scan not found.")
    scan.verified_by_farmer = verified
    scan.verified_at = datetime.now(timezone.utc)
    if treatment_applied is not None:
        scan.treatment_applied = treatment_applied
    if outcome:
        scan.treatment_outcome = outcome
    db.add(scan)
    await db.commit()
    return {"message": "Verification recorded. Thank you."}


# ─── Alerts Router ────────────────────────────────────────────────────────────
alerts_router = APIRouter()

@alerts_router.get("/", response_model=List[AlertResponse])
async def get_alerts(
    db: AsyncSession = Depends(get_db),
    farmer=Depends(get_current_farmer),
):
    alerts = await crud.get_alerts(db, farmer.id)
    return [
        AlertResponse(
            id=a.id,
            alert_type=a.alert_type,
            title=a.title,
            message=a.message,
            severity=a.severity.value if a.severity else "low",
            is_read=a.is_read,
            created_at=a.created_at,
        )
        for a in alerts
    ]


@alerts_router.post("/{alert_id}/read")
async def mark_read(
    alert_id: str,
    db: AsyncSession = Depends(get_db),
    farmer=Depends(get_current_farmer),
):
    await crud.mark_alert_read(db, alert_id, farmer.id)
    await db.commit()
    return {"message": "Alert marked as read."}


# ─── Insights Router ──────────────────────────────────────────────────────────
insights_router = APIRouter()

@insights_router.get("/heatmap")
async def get_heatmap(db: AsyncSession = Depends(get_db)):
    """Regional outbreak heatmap (no auth needed, data is anonymized)."""
    reports = await crud.get_regional_heatmap(db)

    heatmap = [
        {
            "district": r.district,
            "state": r.state,
            "lat": r.lat_center,
            "lon": r.lon_center,
            "disease_class": r.disease_class,
            "scan_count": r.scan_count,
            "avg_severity": round(r.avg_severity_pct or 0, 1),
            "risk_level": _severity_to_risk(r.avg_severity_pct or 0),
        }
        for r in reports
    ]

    if not heatmap:
        heatmap = _mock_heatmap()

    return {"heatmap": heatmap, "total_reports": len(heatmap)}


@insights_router.get("/top-diseases")
async def top_diseases(db: AsyncSession = Depends(get_db)):
    from sqlalchemy import select, func
    from app.database.models import Scan
    result = await db.execute(
        select(Scan.disease_class, Scan.disease_name, func.count(Scan.id).label("count"))
        .where(Scan.disease_class != None)
        .group_by(Scan.disease_class, Scan.disease_name)
        .order_by(func.count(Scan.id).desc())
        .limit(10)
    )
    rows = result.all()
    return [{"disease_class": r[0], "disease_name": r[1], "count": r[2]} for r in rows]


def _severity_to_risk(sev: float) -> str:
    if sev < 10: return "low"
    elif sev < 30: return "moderate"
    elif sev < 60: return "high"
    return "critical"


def _mock_heatmap():
    """Demo data for heatmap."""
    return [
        {"district": "Nashik", "state": "Maharashtra", "lat": 20.0, "lon": 73.8, "disease_class": "Tomato___Late_blight", "scan_count": 23, "avg_severity": 34.2, "risk_level": "moderate"},
        {"district": "Ludhiana", "state": "Punjab", "lat": 30.9, "lon": 75.8, "disease_class": "Corn___Common_rust", "scan_count": 17, "avg_severity": 19.1, "risk_level": "moderate"},
        {"district": "Guntur", "state": "Andhra Pradesh", "lat": 16.3, "lon": 80.4, "disease_class": "Pepper,_bell___Bacterial_spot", "scan_count": 31, "avg_severity": 41.7, "risk_level": "high"},
        {"district": "Shimla", "state": "Himachal Pradesh", "lat": 31.1, "lon": 77.2, "disease_class": "Apple___Apple_scab", "scan_count": 12, "avg_severity": 28.5, "risk_level": "moderate"},
        {"district": "Kolkata", "state": "West Bengal", "lat": 22.6, "lon": 88.4, "disease_class": "Tomato___Early_blight", "scan_count": 8, "avg_severity": 15.2, "risk_level": "low"},
        {"district": "Coimbatore", "state": "Tamil Nadu", "lat": 11.0, "lon": 76.9, "disease_class": "Tomato___Leaf_Mold", "scan_count": 14, "avg_severity": 22.8, "risk_level": "moderate"},
        {"district": "Hyderabad", "state": "Telangana", "lat": 17.4, "lon": 78.5, "disease_class": "Tomato___Late_blight", "scan_count": 19, "avg_severity": 38.9, "risk_level": "high"},
    ]
