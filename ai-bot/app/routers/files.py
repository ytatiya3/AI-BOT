from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.db_setup import get_db
from app.storage import save_upload, save_cleaned
from app.services.cleaner import mock_ai_cleaning_agent
from app.crud import save_file_record
from app.schemas import FileUploadResponse
from app.routers.auth import get_current_user

router = APIRouter(prefix="/files", tags=["files"])

@router.post("/upload", response_model=FileUploadResponse)
async def upload_csv(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user)
):
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are allowed.")
    file_path = save_upload(file)
    df, steps = await mock_ai_cleaning_agent(file_path)
    cleaned_path = save_cleaned(df, file.filename)
    await save_file_record(db, current_user.id, file.filename, cleaned_path, steps)
    return {
        "message": "File cleaned successfully",
        "original_file": file_path,
        "cleaned_file": cleaned_path,
        "steps": steps
    }

@router.get("/download/{filename}")
async def download_cleaned_file(filename: str):
    file_path = f"uploads/cleaned/{filename}"
    return FileResponse(path=file_path, filename=filename, media_type="text/csv")
