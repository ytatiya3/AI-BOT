# Table of Contents
1. [Overview](#overview)
2. [Tech Stack](#tech-stack)
3. [Service Flow & Technology Overview](#service-flow--technology-overview)
4. [Quick Start Guide](#quick-start-guide)
5. [API Endpoints](#api-endpoints)
6. [Example Usage](#example-usage)
7. [AI Cleaning Architecture](#ai-cleaning-architecture)
8. [Features](#features)
9. [Environment](#environment)
10. [Notes](#notes)
11. [API Documentation](#api-documentation)
12. [File Structure](#file-structure)
13. [Dependencies](#dependencies)
14. [Usage](#usage)

# Overview
# AI Data Cleaning Assistant

This FastAPI-based backend allows users to upload messy CSV files, and an AI agent detects and cleans issues like missing values, duplicates, and inconsistent formats.

## Tech Stack
- FastAPI (async)
- SQLAlchemy + PostgreSQL
- Pandas
- LangChain + Google Gemini Pro
- LangChain agent for workflow orchestration
- JWT Authentication

## Service Flow & Technology Overview

### Service Flow
1. **User Registration & Authentication**
   - Users register and log in to receive a JWT token for secure access.
2. **CSV Upload**
   - Authenticated users upload messy CSV files via the `/files/upload` endpoint.
3. **AI-Powered Cleaning**
   - The service uses AI agents to detect and clean issues (missing values, duplicates, format inconsistencies).
   - Cleaning can be automatic or interactive (step-by-step confirmation/rejection of cleaning actions).
4. **Session Management**
   - Each cleaning workflow is tracked as a session in the database.
   - Users can interactively confirm or reject cleaning steps, or run auto-cleaning.
5. **File & Report Download**
   - Cleaned CSV files and PDF reports summarizing the cleaning process are available for download.
6. **History Retrieval**
   - Users can view their cleaning history and previously processed files.

### Technology Used & Functional Mapping
- **FastAPI**: Provides the REST API endpoints and handles HTTP requests/responses.
- **SQLAlchemy + PostgreSQL**: Manages user accounts, cleaning sessions, and file history in a relational database.
- **JWT Authentication**: Secures endpoints and manages user sessions.
- **Pandas**: Performs data cleaning operations on CSV files (missing value imputation, duplicate removal, format normalization).
- **LangChain + Gemini Pro**: Implements intelligent agent-based workflows for data analysis and cleaning.
- **LangChain**: Orchestrates multi-step cleaning workflows with state management.
- **Custom Cleaning Tools**: Specialized tools for handling missing values, duplicates, and format normalization.
- **FPDF**: Generates PDF reports summarizing cleaning steps and results.
- **File Storage**: Organizes uploaded originals, cleaned files, and session reports in the `uploads/` directory structure.

## Quick Setup

1. Set up Python environment:
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

2. Configure environment variables:
```bash
cp .env
# Edit .env and add your Gemini API key:
# GEMINI_API_KEY=your_gemini_api_key_here
```

3. Start the server:
```bash
uvicorn app.main:app --reload
```

Visit http://127.0.0.1:8000/docs to test APIs.

### API Key Setup
The application uses Google's Gemini Pro model for AI-powered cleaning. You'll need to:
1. Get a Gemini API key from Google AI Studio
2. Add it to your .env file as GEMINI_API_KEY

## API Endpoints

### Authentication
- `POST /auth/register` — Register a new user
- `POST /auth/login` — Login and receive JWT token

### File Upload & Download
- `POST /files/upload` — Upload a raw/messy CSV file (JWT required)
- `GET /files/download/{filename}` — Download cleaned CSV file

### Interactive Cleaning Workflow
- `POST /workflow/start` — Start a cleaning session (upload CSV)
- `POST /workflow/next` — Get next detected issue and suggested cleaning step
- `POST /workflow/confirm` — Confirm and apply the current cleaning step
- `POST /workflow/reject` — Reject/skip the current cleaning step
- `POST /workflow/finish` — Finish session and save cleaned file
- `POST /workflow/autoclean` — Run LangChain agent to auto-clean all detected issues
- `POST /workflow/report` — Generate and download a PDF cleaning summary

## Example Usage

### Register & Login
```bash
curl -X POST "http://localhost:8000/auth/register" -H "Content-Type: application/json" -d '{"username": "user", "password": "pass"}'
curl -X POST "http://localhost:8000/auth/login" -H "Content-Type: application/x-www-form-urlencoded" -d "username=user&password=pass"
```

### Upload CSV
```bash
curl -X POST "http://localhost:8000/files/upload" -H "Authorization: Bearer <token>" -F "file=@/path/to/file.csv"
```

### Interactive Workflow
```bash
# Start session
curl -X POST "http://localhost:8000/workflow/start" -H "Authorization: Bearer <token>" -F "file=@/path/to/file.csv"
# Get next step
curl -X POST "http://localhost:8000/workflow/next" -d "session_id=<session_id>"
# Confirm step
curl -X POST "http://localhost:8000/workflow/confirm" -d "session_id=<session_id>"

## Quick Start Guide

### 1. Python Environment Setup
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. PostgreSQL Setup
Install PostgreSQL (if not already installed):
```bash
# macOS (Homebrew)
```
# Ubuntu
sudo apt-get install postgresql postgresql-contrib
```
Start PostgreSQL service:
```bash
# macOS
brew services start postgresql
# Ubuntu
sudo service postgresql start
```
Create database and user:
```bash
psql postgres
CREATE DATABASE ai_bot_db;
CREATE USER ai_bot_user WITH PASSWORD 'yourpassword';
GRANT ALL PRIVILEGES ON DATABASE ai_bot_db TO ai_bot_user;
\q
```

### 3. Environment Variables
```bash
cp .env.example .env
# Edit .env and add your Gemini API key and database settings:
# GEMINI_API_KEY=your_gemini_api_key_here
# DATABASE_URL=postgresql+asyncpg://ai_bot_user:yourpassword@localhost/ai_bot_db
```

### 4. Database Migration
```bash
alembic upgrade head
```

### 5. Start the FastAPI Server
```bash
uvicorn app.main:app --reload
```

Visit http://127.0.0.1:8000/docs to test APIs.

### Gemini API Key Setup
1. Get a Gemini API key from Google AI Studio
2. Add it to your .env file as GEMINI_API_KEY
Create database and user:
```bash
psql postgres
CREATE DATABASE ai_bot_db;
CREATE USER ai_bot_user WITH PASSWORD 'yourpassword';
GRANT ALL PRIVILEGES ON DATABASE ai_bot_db TO ai_bot_user;
\q
```

### 3. Configure environment variables
```bash
cp .env
# Edit .env and add your Gemini API key and database settings:
# GEMINI_API_KEY=your_gemini_api_key_here
# DATABASE_URL=postgresql+asyncpg://ai_bot_user:yourpassword@localhost/ai_bot_db
```

### 4. Run database migrations
```bash
alembic upgrade head
```

### 5. Start the FastAPI server
```bash
uvicorn app.main:app --reload
```

Visit http://127.0.0.1:8000/docs to test APIs.

### API Key Setup
The application uses Google's Gemini Pro model for AI-powered cleaning. You'll need to:
1. Get a Gemini API key from Google AI Studio
2. Add it to your .env file as GEMINI_API_KEY
2. Gemini-powered workflow for issue detection and cleaning
3. Final validation and output generation

### Intelligent Cleaning Process
1. **Analysis Phase**
   - Dataset statistics computation
   - Data quality issue detection
   - Column type inference
   
2. **Planning Phase**
   - Tool selection based on detected issues
   - Optimization of cleaning sequence
   - Strategy formulation
   
3. **Execution Phase**
   - Automated tool application
   - Progress tracking
   - Result validation

### Download PDF Report
```bash
curl -X POST "http://localhost:8000/workflow/report" -d "session_id=<session_id>" --output cleaning_report.pdf
```

## Features
- JWT-based authentication
- CSV upload and cleaning
- AI agent logic (missing values, duplicates, format normalization)
- Interactive and automatic cleaning workflows
- Session persistence in PostgreSQL
- Download cleaned files and PDF reports

## Environment
- Requires `.env` file with PostgreSQL and JWT settings
- See `requirements.txt` for dependencies

## Notes
- All session and file history is stored per user
- LangChain agent enables stepwise and auto-clean workflows
- PDF reports summarize cleaning steps for each session

## API Documentation

### Authentication

#### Register
- **POST /auth/register**
- Registers a new user and returns a JWT token.
- Request Body (JSON):
  ```json
  { "username": "your_username", "password": "your_password" }
  ```
- Curl:
  ```bash
  curl -X POST "http://localhost:8000/auth/register" -H "Content-Type: application/json" -d '{"username":"your_username","password":"your_password"}'
  ```

#### Login
- **POST /auth/login**
- Logs in and returns a JWT token.
- Request Body (form): username, password
- Curl:
  ```bash
  curl -X POST "http://localhost:8000/auth/login" -d "username=your_username&password=your_password"
  ```

#### Protected Route Example
- **GET /auth/protected**
- Example of a protected route requiring JWT.
- Curl:
  ```bash
  curl -X GET "http://localhost:8000/auth/protected" -H "Authorization: Bearer <token>"
  ```

### File Upload & Cleaning

#### Upload CSV and Clean
- **POST /files/upload**
- Upload a CSV file, clean it using AI, and get the cleaned file path and cleaning steps.
- Curl:
  ```bash
  curl -X POST "http://localhost:8000/files/upload" -H "Authorization: Bearer <token>" -F "file=@/path/to/file.csv"
  ```
- Response:
  ```json
  {
    "message": "File cleaned successfully",
    "original_file": "uploads/originals/your_file.csv",
    "cleaned_file": "uploads/cleaned/cleaned_xxxxx.csv",
    "steps": ["step1", "step2", ...]
  }
  ```

#### Download Cleaned File
- **GET /files/download/{filename}**
- Download a cleaned CSV file.
- Curl:
  ```bash
  curl -X GET "http://localhost:8000/files/download/cleaned_xxxxx.csv" --output cleaned_xxxxx.csv
  ```

### Interactive Workflow

#### Start Session
- **POST /workflow/start**
- Start an interactive cleaning session with a CSV file.
- Curl:
  ```bash
  curl -X POST "http://localhost:8000/workflow/start" -H "Authorization: Bearer <token>" -F "file=@/path/to/file.csv"
  ```

#### Get Next Step
- **POST /workflow/next**
- Get the next suggested cleaning step in the session.
- Curl:
  ```bash
  curl -X POST "http://localhost:8000/workflow/next" -d "session_id=<session_id>"
  ```

#### Confirm Step
- **POST /workflow/confirm**
- Confirm the current cleaning step.
- Curl:
  ```bash
  curl -X POST "http://localhost:8000/workflow/confirm" -d "session_id=<session_id>"
  ```

#### Reject Step
- **POST /workflow/reject**
- Reject the current cleaning step.
- Curl:
  ```bash
  curl -X POST "http://localhost:8000/workflow/reject" -d "session_id=<session_id>"
  ```

#### Finish Session
- **POST /workflow/finish**
- Finish the interactive cleaning session.
- Curl:
  ```bash
  curl -X POST "http://localhost:8000/workflow/finish" -d "session_id=<session_id>"
  ```

### Auto-clean with LangChain
- **POST /workflow/autoclean**
- Automatically clean the file using LangChain agent and Gemini.
- Curl:
  ```bash
  curl -X POST "http://localhost:8000/workflow/autoclean" -d "session_id=<session_id>"
  ```

### Download PDF Report
- **POST /workflow/report**
- Download a PDF report of the cleaning session.
- Curl:
  ```bash
  curl -X POST "http://localhost:8000/workflow/report" -d "session_id=<session_id>" --output cleaning_report.pdf
  ```

### Cleaning History
- **GET /history/**
- Retrieve the user's cleaning history.
- Curl:
  ```bash
  curl -X GET "http://localhost:8000/history/" -H "Authorization: Bearer <token>"
  ```

### Error Handling
- All endpoints return standard HTTP error codes (400, 401, etc.) with descriptive messages.
- Only CSV files are accepted for upload.

### File Structure
- `uploads/originals/` — Uploaded original files
- `uploads/cleaned/` — Cleaned CSV files
- `uploads/sessions/` — PDF reports
