import os, shutil
from datetime import datetime

UPLOAD_DIR = "uploads/originals"
CLEANED_DIR = "uploads/cleaned"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(CLEANED_DIR, exist_ok=True)

def save_upload(file):
    filename = file.filename
    path = os.path.join(UPLOAD_DIR, filename)
    with open(path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    return path

def save_cleaned(df, filename):
    cleaned_name = f"cleaned_{datetime.now().strftime('%Y%m%d%H%M%S')}.csv"
    path = os.path.join(CLEANED_DIR, cleaned_name)
    df.to_csv(path, index=False)
    return path
