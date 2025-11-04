from pydantic import BaseModel

class UserCreate(BaseModel):
    username: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class FileUploadResponse(BaseModel):
    message: str
    original_file: str
    cleaned_file: str
    steps: list[str]

class CleaningSessionSchema(BaseModel):
    session_id: str
    user_id: int
    file_path: str
    cleaned_file_path: str | None = None
    steps: str
    current_step: int
    status: str
    created_at: str

    class Config:
        orm_mode = True
