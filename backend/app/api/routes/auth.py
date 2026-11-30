"""
AgriGuard AI — API Authentication Routes
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import timedelta, datetime, timezone
from app.database.session import get_db
from app.database import crud
from app.core.security import create_access_token
from app.core.config import settings
from app.schemas.schemas import FarmerRegister, FarmerLogin, Token, FarmerProfile

router = APIRouter()


@router.post("/register", response_model=Token, status_code=201)
async def register(data: FarmerRegister, db: AsyncSession = Depends(get_db)):
    existing = await crud.get_farmer_by_email(db, data.email)
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered.")

    farmer = await crud.create_farmer(
        db,
        name=data.name,
        email=data.email,
        password=data.password,
        phone=data.phone,
        district=data.district,
        state=data.state,
        preferred_language=data.preferred_language,
        consent_given=data.consent_given,
        consent_timestamp=datetime.now(timezone.utc) if data.consent_given else None,
    )
    await db.commit()

    token = create_access_token(subject=farmer.id)
    return Token(
        access_token=token,
        farmer_id=farmer.id,
        name=farmer.name,
        preferred_language=farmer.preferred_language,
    )


@router.post("/login", response_model=Token)
async def login(data: FarmerLogin, db: AsyncSession = Depends(get_db)):
    farmer = await crud.authenticate_farmer(db, data.email, data.password)
    if not farmer:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )
    if not farmer.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated.")

    await crud.update_farmer_login(db, farmer)
    await db.commit()

    token = create_access_token(subject=farmer.id)
    return Token(
        access_token=token,
        farmer_id=farmer.id,
        name=farmer.name,
        preferred_language=farmer.preferred_language,
    )


@router.get("/me", response_model=FarmerProfile)
async def get_me(
    db: AsyncSession = Depends(get_db),
    farmer_id: str = Depends(lambda: None),  # replaced by deps
):
    pass  # implemented via dependency injection below


from app.api.deps import get_current_farmer

@router.get("/profile", response_model=FarmerProfile)
async def get_profile(
    db: AsyncSession = Depends(get_db),
    farmer=Depends(get_current_farmer),
):
    scan_count = await crud.get_scan_count(db, farmer.id)
    return FarmerProfile(
        id=farmer.id,
        name=farmer.name,
        email=farmer.email,
        phone=farmer.phone,
        district=farmer.district,
        state=farmer.state,
        preferred_language=farmer.preferred_language,
        consent_given=farmer.consent_given,
        created_at=farmer.created_at,
        scan_count=scan_count,
    )
