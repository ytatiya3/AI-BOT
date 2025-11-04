import pandas as pd
from app.services.agent_tools import MissingValueTool, DuplicateRemover, FormatNormalizer

# Define LangChain tool wrappers
def missing_value_tool(df):
    result = MissingValueTool.apply(df)
    return result["df"], result["log"]

def duplicate_remover_tool(df):
    result = DuplicateRemover.apply(df)
    return result["df"], result["log"]

def format_normalizer_tool(df):
    result = FormatNormalizer.apply(df)
    return result["df"], result["log"]

# Agent logic: analyze and apply only needed tools
def detect_issues(df):
    issues = []
    if df.isnull().values.any():
        issues.append('missing')
    if df.duplicated().any():
        issues.append('duplicate')
    # Check for inconsistent formatting (simple heuristic: mixed case in object columns)
    for col in df.select_dtypes(include='object').columns:
        if any(df[col].str.contains(r'[A-Z]')) and any(df[col].str.contains(r'[a-z]')):
            issues.append('format')
            break
    return issues

async def ai_cleaning_agent(file_path: str):
    df = pd.read_csv(file_path)
    steps = []
    issues = detect_issues(df)
    if 'missing' in issues:
        result = MissingValueTool.apply(df)
        df, step = result["df"], result["log"]
        steps.append(step)
    if 'duplicate' in issues:
        result = DuplicateRemover.apply(df)
        df, step = result["df"], result["log"]
        steps.append(step)
    if 'format' in issues:
        result = FormatNormalizer.apply(df)
        df, step = result["df"], result["log"]
        steps.append(step)
    return df, steps
