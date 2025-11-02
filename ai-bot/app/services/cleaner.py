import pandas as pd
from app.services.agent_tools import MissingValueTool, DuplicateRemover, FormatNormalizer

async def mock_ai_cleaning_agent(file_path: str):
    df = pd.read_csv(file_path)
    steps = []

    df, step = MissingValueTool.apply(df)
    steps.append(step)
    df, step = DuplicateRemover.apply(df)
    steps.append(step)
    df, step = FormatNormalizer.apply(df)
    steps.append(step)

    return df, steps
