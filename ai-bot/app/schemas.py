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
