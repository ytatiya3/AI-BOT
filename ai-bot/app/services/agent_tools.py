import pandas as pd

class MissingValueTool:
    @staticmethod
    def apply(df):
        df = df.fillna("N/A")
        return {"df": df, "log": "Filled missing values with 'N/A'"}

class DuplicateRemover:
    @staticmethod
    def apply(df):
        before = len(df)
        df = df.drop_duplicates()
        after = len(df)
        return {"df": df, "log": f"Removed {before - after} duplicate rows"}

class FormatNormalizer:
    @staticmethod
    def apply(df):
        for col in df.columns:
            if df[col].dtype == object:
                df[col] = df[col].astype(str).str.strip().str.lower()
        return {"df": df, "log": "Normalized text formatting"}
