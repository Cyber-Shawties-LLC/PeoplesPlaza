# models/sentiment/sentiment_utils.py

import os
import asyncio
from typing import Dict, Any, Optional

# Assuming model_loader.py is two directories up and imports are relative
# You may need to adjust the import path based on how your app/ directory is structured
# For simplicity, we'll assume a path that works when run from app/
# In a real project, you'd configure the Python path or use an absolute import.

# For this example, let's assume a simplified import path for model_loader.py
# In 'main.py' or 'orchestrator.py', you would use an absolute import:
# from app.model_loader import load_model_pipeline
# For this utility file, we will treat 'model_loader' as available.

# --- Placeholder for model loading logic ---
# You must adjust this import based on your specific execution environment.
# For now, we'll assume a direct import:
try:
    from app.model_loader import load_model_pipeline
except ImportError:
    # Fallback/Mock for utility testing outside the main app run
    print("Warning: Could not import load_model_pipeline. Using mock function.")
    def load_model_pipeline(agent_name: str):
        print(f"Mocking model load for {agent_name}...")
        return lambda texts: [
            {'label': 'NEUTRAL', 'score': 0.95} if 'civic' in texts else {'label': 'NEGATIVE', 'score': 0.8}
        ]

# Global variable to store the loaded pipeline for re-use
SENTIMENT_PIPELINE: Optional[Any] = None
AGENT_NAME = "penny-sentiment-agent"

def _initialize_sentiment_pipeline():
    """Initializes the sentiment pipeline only once."""
    global SENTIMENT_PIPELINE
    if SENTIMENT_PIPELINE is None:
        print(f"Loading {AGENT_NAME}...")
        # load_model_pipeline reads from model_config.json
        SENTIMENT_PIPELINE = load_model_pipeline(AGENT_NAME)
        print(f"Model {AGENT_NAME} loaded.")

# Initialize the pipeline when the module is imported
_initialize_sentiment_pipeline()


async def get_sentiment_analysis(text: str) -> Dict[str, Any]:
    """
    Runs sentiment analysis on the input text using the loaded pipeline.

    Args:
        text: The string of text to analyze.

    Returns:
        A dictionary containing the sentiment label and score.
    """
    global SENTIMENT_PIPELINE

    if not SENTIMENT_PIPELINE:
        # Should not happen if _initialize_sentiment_pipeline runs, but good for safety
        _initialize_sentiment_pipeline()

    # Hugging Face pipeline inference is typically synchronous.
    # To prevent blocking the main FastAPI event loop, we run it in a separate thread
    # using 'run_in_executor'.
    try:
        # The pipeline accepts a list of texts and returns a list of results.
        # We wrap the synchronous call in an awaitable coroutine.
        loop = asyncio.get_event_loop()
        
        # Use a list for batch processing, even if it's a batch of one
        results = await loop.run_in_executor(
            None, # Use the default ThreadPoolExecutor
            SENTIMENT_PIPELINE, 
            [text]
        )
        
        # The result is typically a list of dicts, e.g., 
        # [{'label': 'LABEL_X', 'score': 0.99}]
        if results and isinstance(results[0], dict):
            # Return the first (and only) result
            return results[0]
        else:
            return {"label": "ERROR", "score": 0.0, "message": "Inference returned unexpected format."}

    except Exception as e:
        # Use logging_utils.py in the final version
        print(f"Error during sentiment analysis inference: {e}")
        return {"label": "ERROR", "score": 0.0, "message": str(e)}

# --- Example of how to integrate this into router.py ---
# @router.post("/sentiment")
# async def analyze_sentiment_route(request: SentimentRequest):
#     result = await get_sentiment_analysis(request.text)
#     return {"analysis": result}