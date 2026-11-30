"""
AgriGuard AI — API Dependencies (Auth middleware)
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db
from app.database.crud import get_farmer_by_id
from app.core.security import decode_access_token

security = HTTPBearer()


async def get_current_farmer(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
):
    token = credentials.credentials
    farmer_id = decode_access_token(token)
    if not farmer_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    farmer = await get_farmer_by_id(db, farmer_id)
    if not farmer or not farmer.is_active:
        raise HTTPException(status_code=404, detail="Farmer not found.")
    return farmer
