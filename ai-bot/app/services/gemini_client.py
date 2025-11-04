import google.generativeai as genai
import pandas as pd
import re
from io import StringIO
# Assuming app.config is available in the execution environment
from app.config import settings


# --- CORE LLM CLIENT ---

class GeminiClient:
    """
    Manages direct interactions with the Gemini API for various data cleaning tasks.
    """

    def __init__(self, debug: bool = False):
        self.model = "gemini-2.5-flash"
        self.debug = debug
        
        import logging
        self.logger = logging.getLogger(__name__)

        try:
            self.logger.info(f"Initializing Gemini client with model: {self.model}")
            genai.configure(api_key=settings.gemini_api_key)
            self.gen_model = genai.GenerativeModel(self.model)
            self.logger.debug("Gemini client initialized successfully")
        except AttributeError as e:
            self.logger.error(f"Configuration Error: settings.gemini_api_key not found. Exception: {e}")
            self.gen_model = None
        except Exception as e:
            self.logger.error(f"Gemini API initialization error: {e}", exc_info=True)
            self.gen_model = None

    def ask(self, prompt: str) -> str:
        """Sends a prompt to the configured Gemini model."""
        if not self.gen_model:
            error_msg = "Gemini API error: Model client not initialized due to missing API key or configuration."
            self.logger.error(error_msg)
            return error_msg

        try:
            self.logger.debug(f"Sending prompt to Gemini: {prompt[:100]}...")  
            response = self.gen_model.generate_content(prompt)
            self.logger.debug(f"Received response from Gemini: {response.text[:100]}...")  
            return response.text
        except Exception as e:
            error_msg = f"Gemini API error: {e} (Model: {self.model})"
            self.logger.error(error_msg, exc_info=True)
            if self.debug:
                print(error_msg)
            return error_msg

    def detect_issues(self, csv_sample: str) -> str:
        """Prompts the model to analyze a CSV sample for data quality issues."""
        prompt = (
            f"Analyze the following CSV data sample and list any data quality issues "
            f"you find, such as missing values, duplicates, formatting inconsistencies, "
            f"incorrect data types, or outliers. Provide the analysis in a bulleted list.\n"
            f"--- CSV DATA SAMPLE ---\n{csv_sample}"
        )
        return self.ask(prompt)

    def suggest_cleaning(self, csv_sample: str, issues: str) -> str:
        """Prompts the model to suggest step-by-step cleaning actions."""
        prompt = (
            f"Given the following CSV data sample and detected data quality issues, "
            f"suggest step-by-step cleaning actions required to resolve these issues. "
            f"Be precise about the columns and the transformation logic.\n"
            f"--- CSV DATA SAMPLE ---\n{csv_sample}\n"
            f"--- DETECTED ISSUES ---\n{issues}"
        )
        return self.ask(prompt)

    def apply_cleaning(self, csv_sample: str, cleaning_steps: str) -> str:
        """
        Prompts the model to apply cleaning steps and return ONLY the cleaned CSV.
        The prompt explicitly requests a markdown code block for reliable extraction.
        """
        prompt = (
            f"Given the following original CSV data and the cleaning steps to apply:\n"
            f"--- ORIGINAL DATA ---\n{csv_sample}\n"
            f"--- CLEANING STEPS ---\n{cleaning_steps}\n"
            f"Apply the cleaning steps and **return ONLY the final cleaned CSV data**. "
            f"DO NOT include any commentary, explanations, or extraneous text. "
            f"Wrap the cleaned CSV output in a single markdown code block (e.g., ```csv\n...data...\n```)."
        )
        return self.ask(prompt)

class GeminiAgent:
    """
    An agent that interfaces between Pandas DataFrames and the GeminiClient.
    """

    def __init__(self, gemini_client: GeminiClient):
        self.gemini = gemini_client

    def _extract_csv_from_markdown(self, text: str) -> str:
        """Extracts the content from a markdown code block."""
        match = re.search(r"```(?:csv)?\n([\s\S]*?)```", text)
        if match:
            return match.group(1).strip()
        return text.strip()  

    def detect_issues(self, df: pd.DataFrame) -> str:
        csv_sample = df.head(20).to_csv(index=False)
        return self.gemini.detect_issues(csv_sample)

    def suggest_cleaning(self, df: pd.DataFrame, issues: str) -> str:
        csv_sample = df.head(20).to_csv(index=False)
        return self.gemini.suggest_cleaning(csv_sample, issues)

    def apply_cleaning(self, df: pd.DataFrame, cleaning_steps: str) -> pd.DataFrame:
        csv_sample = df.to_csv(index=False)
        cleaned_csv = self.gemini.apply_cleaning(csv_sample, cleaning_steps)
        extracted_csv = self._extract_csv_from_markdown(cleaned_csv)
        try:
            cleaned_df = pd.read_csv(StringIO(extracted_csv))
        except Exception:
            cleaned_df = df.copy() 
        return cleaned_df
