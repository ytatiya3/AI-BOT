import openai
import pandas as pd
from app.config import settings

openai.api_key = settings.openai_api_key

class OpenAIClient:
    def __init__(self, model="gpt-3.5-turbo"):
        self.model = model

    def ask(self, prompt: str) -> str:
        try:
            response = openai.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=1024
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"OpenAI API error: {str(e)}"

    def detect_issues(self, csv_sample: str) -> str:
        prompt = f"Analyze the following CSV data and list any data quality issues (missing values, duplicates, formatting, etc.):\n{csv_sample}"
        return self.ask(prompt)

    def suggest_cleaning(self, csv_sample: str, issues: str) -> str:
        prompt = f"Given the following CSV data and detected issues:\nData:\n{csv_sample}\nIssues:\n{issues}\nSuggest step-by-step cleaning actions."
        return self.ask(prompt)

    def apply_cleaning(self, csv_sample: str, cleaning_steps: str) -> str:
        prompt = f"Given the following CSV data and cleaning steps:\nData:\n{csv_sample}\nCleaning Steps:\n{cleaning_steps}\nReturn the cleaned CSV data."
        return self.ask(prompt)

class OpenAIAgent:
    def __init__(self, openai_client):
        self.openai = openai_client

    def detect_issues(self, df: pd.DataFrame) -> str:
        csv_sample = df.head(20).to_csv(index=False)
        return self.openai.detect_issues(csv_sample)

    def suggest_cleaning(self, df: pd.DataFrame, issues: str) -> str:
        csv_sample = df.head(20).to_csv(index=False)
        return self.openai.suggest_cleaning(csv_sample, issues)

    def apply_cleaning(self, df: pd.DataFrame, cleaning_steps: str) -> pd.DataFrame:
        csv_sample = df.to_csv(index=False)
        cleaned_csv = self.openai.apply_cleaning(csv_sample, cleaning_steps)
        from io import StringIO
        try:
            cleaned_df = pd.read_csv(StringIO(cleaned_csv))
        except Exception:
            cleaned_df = df
        return cleaned_df
