from fastapi import FastAPI
from app.routers import auth, files, history

app = FastAPI(title="AI Data Cleaning Assistant")

app.include_router(auth.router)
app.include_router(files.router)
app.include_router(history.router)
