from langchain_core.tools import Tool
from langchain_core.prompts import ChatPromptTemplate
from langchain.agents import AgentExecutor
from langchain_google_genai import ChatGoogleGenerativeAI
from app.services.agent_tools import MissingValueTool, DuplicateRemover, FormatNormalizer
import pandas as pd
from typing import Dict, Any, List, Optional
import os

class DataCleaningTool(Tool):
    name: str
    description: str
    tool_class: Any
    
    def __init__(self, name: str, description: str, tool_class: Any):
        super().__init__(
            name=name,
            description=description,
            func=self._run,
            tool_class=tool_class
        )
        self.tool_class = tool_class
    
    def _run(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Execute the cleaning tool on the DataFrame.
        
        Args:
            df: Input DataFrame to clean
            
        Returns:
            Dict containing cleaned DataFrame and log message
            {
                "df": pd.DataFrame,  # Cleaned DataFrame
                "log": str          # Description of what was cleaned
            }
        """
        result = self.tool_class.apply(df)
        if isinstance(result, dict):
            return result
        elif isinstance(result, tuple) and len(result) == 2:
            cleaned_df, step_desc = result
            return {"df": cleaned_df, "log": step_desc}
        else:
            return {"df": df, "log": str(result)}

class DataCleaningAgent:
    def __init__(self):
        # Initialize Gemini-based LLM
        from app.config import settings
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=settings.gemini_api_key,
            temperature=0.3,
            convert_system_message_to_human=True
        )
        
        # Initialize tools with detailed descriptions
        self.tools = [
            DataCleaningTool(
                name="missing_value_tool",
                description="Tool for handling missing values in datasets. Use when you detect null, NaN, or empty values.",
                tool_class=MissingValueTool
            ),
            DataCleaningTool(
                name="duplicate_remover",
                description="Tool for identifying and removing duplicate entries from datasets.",
                tool_class=DuplicateRemover
            ),
            DataCleaningTool(
                name="format_normalizer",
                description="Tool for standardizing data formats across columns (dates, numbers, text).",
                tool_class=FormatNormalizer
            )
        ]

        # Create the prompt template
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a data cleaning expert. Your task is to analyze datasets and use the available tools to clean them.
            Follow this process:
            1. Analyze the dataset statistics
            2. Identify data quality issues
            3. Use appropriate tools to fix the issues
            4. Document each step taken"""),
            ("human", "{input}"),
            ("human", "Based on the dataset analysis, what cleaning steps should be taken?")
        ])

        # Create the agent executor without verbose output
        self.agent_executor = AgentExecutor(
            agent=prompt,
            tools=self.tools,
            llm=self.llm,
            verbose=False,  # Disable verbose output to prevent StdOutCallbackHandler warnings
            max_iterations=5,
            handle_parsing_errors=True
        )
    
    def suggest_next_step(self, df: pd.DataFrame, previous_steps: List[str]) -> Dict[str, Any]:
        """
        Suggest the next cleaning step based on the current state of the data and previous steps.
        
        Args:
            df: DataFrame to analyze
            previous_steps: List of cleaning steps already performed
            
        Returns:
            Dict containing suggestion and current DataFrame
            {
                "df": pd.DataFrame,
                "log": str  # Description of suggested next step
            }
        """
        # Analyze current data state
        stats = df.describe()
        missing = df.isnull().sum().to_dict()
        duplicates = df.duplicated().sum()
        
        # Create context about previous steps and current state
        context = f"""
        Previous steps taken: {', '.join(previous_steps) if previous_steps else 'None'}
        
        Current data state:
        - Shape: {df.shape}
        - Missing values: {missing}
        - Duplicate rows: {duplicates}
        
        Suggest ONE specific next step to improve data quality.
        """
        
        result = self.llm.invoke(context)
        return {
            "df": df,
            "log": result.content
        }

    def clean_data(self, df: pd.DataFrame) -> Dict[str, Any]:
        import logging
        logger = logging.getLogger(__name__)
        logger.debug(f"[DataCleaningAgent.clean_data] Called with DataFrame shape: {df.shape}")
        try:
            input_text = f"""
            Dataset Summary:
            - Rows: {len(df)}
            - Columns: {len(df.columns)}
            - Column types: {df.dtypes.to_dict()}
            - Missing values: {df.isnull().sum().to_dict()}
            - Sample (first 2 rows): {df.head(2).to_dict()}
            
            Available cleaning tools:
            1. missing_value_tool: For handling null/NaN values
            2. duplicate_remover: For removing duplicate entries
            3. format_normalizer: For standardizing data formats
            """
            logger.debug(f"[DataCleaningAgent.clean_data] Invoking agent_executor with input_text: {input_text[:200]}...")
            result = self.agent_executor.invoke({
                "input": input_text,
                "df": df
            })
            logger.debug(f"[DataCleaningAgent.clean_data] agent_executor result: {type(result)} {result}")
            final_df = df
            steps = []
            if "intermediate_steps" in result:
                for step in result["intermediate_steps"]:
                    action, output = step
                    if isinstance(output, dict):
                        if "df" in output:
                            final_df = output["df"]
                        if "log" in output:
                            steps.append(output["log"])
            if "output" in result:
                steps.append(result["output"])
            steps = [step for step in steps if step]
            logger.debug(f"[DataCleaningAgent.clean_data] Returning final_df shape: {final_df.shape}, steps: {steps}")
            return {
                "df": final_df,
                "logs": steps
            }
        except Exception as e:
            import traceback
            logger.error(f"[DataCleaningAgent.clean_data] Exception: {e}\n{traceback.format_exc()}")
            steps = []
            steps.append(f"Error during cleaning: {str(e)}")
            return df, steps