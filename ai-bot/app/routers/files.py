from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.db_setup import get_db
from app.storage import save_upload, save_cleaned
from app.services.cleaner import mock_ai_cleaning_agent
from app.crud import save_file_record
from app.schemas import FileUploadResponse

router = APIRouter(prefix="/files", tags=["files"])

@router.post("/upload", response_model=FileUploadResponse)
async def upload_csv(file: UploadFile = File(...), db: AsyncSession = Depends(get_db)):
    file_path = save_upload(file)
    df, steps = await mock_ai_cleaning_agent(file_path)
    cleaned_path = save_cleaned(df, file.filename)
    await save_file_record(db, 1, file.filename, cleaned_path, steps)
    return {"message": "File cleaned successfully", "original_file": file_path, "cleaned_file": cleaned_path, "steps": steps}
