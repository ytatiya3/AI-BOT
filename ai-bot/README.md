# AI Data Cleaning Assistant

This FastAPI-based backend allows users to upload messy CSV files, and an AI agent detects and cleans issues like missing values, duplicates, and inconsistent formats.

## Tech Stack
- FastAPI (async)
- SQLAlchemy + PostgreSQL
- Pandas
- LangChain (mocked)
- JWT Authentication

## Quick Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env .env
uvicorn app.main:app --reload
```

Visit http://127.0.0.1:8000/docs to test APIs.
