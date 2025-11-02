from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.db_setup import get_db
from app.crud import get_history

router = APIRouter(prefix="/history", tags=["history"])

@router.get("/")
async def list_history(db: AsyncSession = Depends(get_db)):
    records = await get_history(db, 1)
    return records
