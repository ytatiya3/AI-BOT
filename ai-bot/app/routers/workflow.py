# --- PDF Report Endpoint ---
from fastapi import Body
import io
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.db_setup import get_db
from app.routers.auth import get_current_user
import logging

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)
from app.storage import save_upload
from app.services.gemini_client import GeminiClient, GeminiAgent
from app.services.langchain_tools import DataCleaningAgent
import pandas as pd
import uuid
import os
from fastapi.responses import FileResponse, StreamingResponse
from fpdf import FPDF
from app import crud
from app.models import CleaningSession
import json
import time

router = APIRouter(prefix="/workflow", tags=["workflow"])

SESSION_DIR = "uploads/sessions"
os.makedirs(SESSION_DIR, exist_ok=True)

gemini_client = GeminiClient()
gemini_agent = GeminiAgent(gemini_client)


@router.post("/start")
async def start_cleaning_session(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user)
):
    logger.info(f"Starting new cleaning session for file: {file.filename}")
    if not file.filename.lower().endswith(".csv"):
        logger.warning(f"Invalid file type attempted: {file.filename}")
        raise HTTPException(status_code=400, detail="Only CSV files are allowed.")
    try:
        file_path = save_upload(file)
        logger.debug(f"File saved to: {file_path}")
        
        try:
            df = pd.read_csv(file_path)
            
            if df.empty:
                raise ValueError("The CSV file is empty")
            
        except pd.errors.EmptyDataError:
            logger.error("Empty CSV file uploaded")
            raise HTTPException(status_code=400, detail="The CSV file is empty")
        except pd.errors.ParserError as e:
            logger.error(f"CSV parsing error: {str(e)}")
            raise HTTPException(status_code=400, detail="Invalid CSV format")
            
        logger.info("Starting issue detection with Gemini agent")
        try:
            issues = gemini_agent.detect_issues(df)
            if isinstance(issues, list):
                issue_count = len(issues)
            else:
                issue_count = 1
                issues = [issues]
                
            logger.debug(f"Issue count: {issue_count}")
            logger.debug(f"Detected issues: {issues}")
            
            if issue_count > 100:  # Arbitrary threshold for suspiciously high number of issues
                logger.warning(f"Unusually high number of issues detected: {issue_count}")
        except Exception as e:
            logger.error(f"Error in issue detection: {str(e)}", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Issue detection failed: {str(e)}")
        
        session_id = str(uuid.uuid4())
        steps = json.dumps([])
        logger.info(f"Creating cleaning session {session_id} for user {current_user.id}")
        await crud.create_cleaning_session(db, session_id, current_user.id, file_path, steps, 0, "active")
        
        rows = int(len(df))
        columns = int(len(df.columns))
        missing_cells = int(df.isnull().sum().sum())
        duplicates = int(df.duplicated().sum())
        issue_count = int(issue_count)

        issue_types = []
        for issue in issues:
            if isinstance(issue, str):
                if 'Missing Values' in issue:
                    issue_types.append('Missing Values')
                if 'Duplicate' in issue:
                    issue_types.append('Duplicates')
                if 'Formatting' in issue or 'format' in issue:
                    issue_types.append('Formatting')
                if 'Incorrect Data Types' in issue or 'data type' in issue:
                    issue_types.append('Incorrect Data Types')
                if 'Outlier' in issue or 'outlier' in issue:
                    issue_types.append('Outliers')
        issue_types = list(dict.fromkeys(issue_types))  # Remove duplicates, preserve order
        summary = [
            f"Session started for file '{file.filename}' ({rows} rows, {columns} columns)",
            f"Detected {issue_count} data issues: {', '.join(issue_types) if issue_types else 'N/A'}"
        ]
        return {
            "id": session_id,
            "summary": summary,
            "details": {
                "issues": issues,
                "file_info": {
                    "rows": rows,
                    "columns": columns,
                    "missing_cells": missing_cells,
                    "duplicates": duplicates
                }
            }
        }
        
    except Exception as e:
        logger.error(f"Error in start_cleaning_session: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/next")
async def next_step(session_id: str, db: AsyncSession = Depends(get_db)):
    logger.info(f"Getting next step for session: {session_id}")
    session = await crud.get_cleaning_session_by_id(db, session_id)
    if not session:
        logger.warning(f"Session not found: {session_id}")
        raise HTTPException(status_code=404, detail="Session not found.")

    df = pd.read_csv(session.file_path)
    try:
        cleaning_agent = DataCleaningAgent()
        steps = json.loads(session.steps if session.steps else "[]")
        result = cleaning_agent.suggest_next_step(df, steps)
        
        cleaned_df = None
        agent_steps = []
        
        if isinstance(result, dict):
            cleaned_df = result.get("df", df)
            agent_steps = result.get("log", result.get("logs", []))
            if isinstance(agent_steps, str):
                agent_steps = [agent_steps]
        elif isinstance(result, tuple) and len(result) == 2:
            cleaned_df, step = result
            agent_steps = [step] if isinstance(step, str) else step
        else:
            logger.warning(f"Unexpected result format from cleaning agent: {type(result)}")
            cleaned_df = df
            agent_steps = ["Cleaning step completed"]

        if cleaned_df is None:
            cleaned_df = df
            
        if not isinstance(agent_steps, list):
            agent_steps = [str(agent_steps)]
        
       
        agent_steps = [step for step in agent_steps if step]
        if not agent_steps:
            agent_steps = ["Cleaning step completed"]

        cleaned_filename = f"cleaned_{int(time.time())}.csv"
        cleaned_path = f"uploads/cleaned/{cleaned_filename}"
        cleaned_df.to_csv(cleaned_path, index=False)

        steps.extend(agent_steps)
        await crud.update_cleaning_session(
            db,
            session_id,
            cleaned_file_path=cleaned_path,
            status="in_progress",
            steps=json.dumps(steps),
            current_step=session.current_step + 1
        )

        if agent_steps:
            step_desc = agent_steps[0]
            step_type = step_desc.split(':')[0] if ':' in step_desc else step_desc
            step_type = step_type.strip()
        else:
            step_type = "Cleaning step"
            
        summary = [f"Next cleaning step: {step_type}"]
        details = {
            "file": cleaned_filename,
            "status": "in_progress",
            "current_step": session.current_step + 1,
            "steps": steps
        }
        return {"summary": summary, "details": details}
    except Exception as e:
        logger.error(f"Auto-clean failed: {e}")
        raise HTTPException(status_code=500, detail="Auto-clean failed.")

@router.post("/confirm")
async def confirm_step(session_id: str, db: AsyncSession = Depends(get_db)):
    logger.info(f"Confirming step for session: {session_id}")
    session = await crud.get_cleaning_session_by_id(db, session_id)
    if not session:
        logger.warning(f"Session not found: {session_id}")
        raise HTTPException(status_code=404, detail="Session not found.")
    steps = json.loads(session.steps if session.steps else "[]")
    steps.append("Step confirmed")
    await crud.update_cleaning_session(
        db,
        session_id,
        steps=json.dumps(steps),
        current_step=session.current_step + 1
    )
    summary = ["Step confirmed and saved."]
    details = {"status": "confirmed", "next_step": session.current_step + 1, "steps": steps}
    return {"summary": summary, "details": details}

@router.post("/reject")
async def reject_step(session_id: str, db: AsyncSession = Depends(get_db)):
    session = await crud.get_cleaning_session_by_id(db, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    steps = json.loads(session.steps)
    steps.append("Step rejected")
    await crud.update_cleaning_session(db, session_id, steps=json.dumps(steps), current_step=session.current_step+1)
    summary = ["Step rejected/skipped"]
    details = {"status": "rejected", "next_step": session.current_step + 1}
    return {"summary": summary, "details": details}

@router.post("/finish")
async def finish_workflow(session_id: str, db: AsyncSession = Depends(get_db)):
    logger.info(f"Finishing workflow for session: {session_id}")
    session = await crud.get_cleaning_session_by_id(db, session_id)
    if not session:
        logger.warning(f"Session not found: {session_id}")
        raise HTTPException(status_code=404, detail="Session not found.")
    df = pd.read_csv(session.file_path)
    cleaned_filename = f"cleaned_{int(time.time())}.csv"
    cleaned_path = f"uploads/cleaned/{cleaned_filename}"
    df.to_csv(cleaned_path, index=False)
    await crud.update_cleaning_session(db, session_id, cleaned_file_path=cleaned_path, status="finished")
    summary = [f"Workflow finished. Cleaned file: {cleaned_filename}"]
    details = {"file": cleaned_filename, "status": "finished"}
    return {"summary": summary, "details": details}

@router.post("/autoclean")
async def auto_clean_with_langgraph(session_id: str, db: AsyncSession = Depends(get_db)):
    logger.info(f"[AUTOCLEAN] Starting auto-clean process for session: {session_id}")
    session = await crud.get_cleaning_session_by_id(db, session_id)
    if not session:
        logger.warning(f"[AUTOCLEAN] Session not found: {session_id}")
        raise HTTPException(status_code=404, detail="Session not found.")
    try:
        logger.debug(f"[AUTOCLEAN] Reading file: {session.file_path}")
        df = pd.read_csv(session.file_path)
        logger.debug(f"[AUTOCLEAN] DataFrame shape: {df.shape}")
        cleaning_agent = DataCleaningAgent()
        logger.debug(f"[AUTOCLEAN] Invoking DataCleaningAgent.clean_data")
        result = cleaning_agent.clean_data(df)
        logger.debug(f"[AUTOCLEAN] Result from clean_data: {type(result)} {result}")

       
        if isinstance(result, dict) and "df" in result:
            cleaned_df = result["df"]
        elif isinstance(result, tuple) and len(result) == 2:
            cleaned_df = result[0]
        else:
            cleaned_df = df

        cleaned_filename = f"cleaned_{int(time.time())}.csv"
        cleaned_path = f"uploads/cleaned/{cleaned_filename}"
        logger.debug(f"[AUTOCLEAN] Saving cleaned file to: {cleaned_path}")
        cleaned_df.to_csv(cleaned_path, index=False)

        await crud.update_cleaning_session(
            db,
            session_id,
            cleaned_file_path=cleaned_path,
            status="finished"
        )

        logger.info(f"[AUTOCLEAN] Auto-clean complete for session: {session_id}")
        summary = [f"Auto-clean complete. Cleaned file: {cleaned_filename}"]
        details = {"file": cleaned_filename, "status": "finished"}
        return {"summary": summary, "details": details}
    except Exception as e:
        import traceback
        error_msg = str(e)
        logger.error(f"[AUTOCLEAN] Auto-clean failed: {error_msg}\n{traceback.format_exc()}")
        return {
            "summary": ["Auto-clean failed."],
            "details": {
                "error": error_msg
            }
        }



@router.post("/report")
async def generate_pdf_report(
    session_id: str = Body(..., embed=True),
    db: AsyncSession = Depends(get_db)
):
    logger.info(f"[REPORT] Generating PDF report for session: {session_id}")
    session = await crud.get_cleaning_session_by_id(db, session_id)
    if not session:
        logger.warning(f"[REPORT] Session not found: {session_id}")
        raise HTTPException(status_code=404, detail="Session not found.")

    # Gather session info
    file_path = session.file_path
    cleaned_file_path = session.cleaned_file_path
    status = session.status
    created_at = session.created_at.strftime('%Y-%m-%d %H:%M:%S') if session.created_at else "N/A"
    steps = []
    try:
        steps = json.loads(session.steps) if session.steps else []
    except Exception:
        pass

    try:
        import pandas as pd
        df = pd.read_csv(file_path)
        cleaned_df = pd.read_csv(cleaned_file_path) if cleaned_file_path else None
        file_info = {
            "rows": len(df),
            "columns": len(df.columns),
            "missing_cells": int(df.isnull().sum().sum()),
            "duplicates": int(df.duplicated().sum()),
            "columns_list": list(df.columns)
        }
    except Exception as e:
        file_info = {"error": str(e)}
        cleaned_df = None

    # Generate PDF
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(0, 10, "Data Cleaning Report", ln=True, align="C")
    pdf.set_font("Arial", '', 12)
    pdf.ln(5)
    pdf.cell(0, 10, f"Session ID: {session_id}", ln=True)
    pdf.cell(0, 10, f"Status: {status}", ln=True)
    pdf.cell(0, 10, f"Created At: {created_at}", ln=True)
    pdf.ln(5)
    pdf.set_font("Arial", 'B', 13)
    pdf.cell(0, 10, "Original File Info:", ln=True)
    pdf.set_font("Arial", '', 12)
    if 'error' not in file_info:
        pdf.cell(0, 8, f"Rows: {file_info['rows']}", ln=True)
        pdf.cell(0, 8, f"Columns: {file_info['columns']}", ln=True)
        pdf.cell(0, 8, f"Missing Cells: {file_info['missing_cells']}", ln=True)
        pdf.cell(0, 8, f"Duplicates: {file_info['duplicates']}", ln=True)
        pdf.multi_cell(0, 8, f"Columns: {', '.join(file_info['columns_list'])}")
    else:
        pdf.cell(0, 8, f"Error reading file: {file_info['error']}", ln=True)
    pdf.ln(5)
    pdf.set_font("Arial", 'B', 13)
    pdf.cell(0, 10, "Cleaning Steps / Logs:", ln=True)
    pdf.set_font("Arial", '', 12)
    if steps:
        for i, step in enumerate(steps, 1):
            pdf.multi_cell(0, 8, f"{i}. {step}")
    else:
        pdf.cell(0, 8, "No cleaning steps recorded.", ln=True)
    pdf.ln(5)
    if cleaned_df is not None:
        pdf.set_font("Arial", 'B', 13)
        pdf.cell(0, 10, "Cleaned File Preview (first 5 rows):", ln=True)
        pdf.set_font("Arial", '', 10)
        preview = cleaned_df.head(5).to_string(index=False)
        for line in preview.split('\n'):
            pdf.cell(0, 6, line, ln=True)
    
    pdf_bytes = pdf.output(dest='S').encode('latin1')
    pdf_output = io.BytesIO(pdf_bytes)
    pdf_output.seek(0)

    logger.info(f"[REPORT] PDF report generated for session: {session_id}")
    return StreamingResponse(
        pdf_output,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=cleaning_report.pdf"}
    )
