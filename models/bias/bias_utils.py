# models/bias/bias_utils.py

import asyncio
from typing import Dict, Any, Optional, List

# --- Model Loader Import ---
try:
    from app.model_loader import load_model_pipeline
except ImportError:
    print("Warning: Could not import load_model_pipeline. Using mock function.")
    def load_model_pipeline(agent_name: str):
        print(f"Mocking model load for {agent_name}...")
        def mock_classifier(texts, candidate_labels, **kwargs):
             return {'sequence': texts[0], 'labels': ['biased', 'neutral'], 'scores': [0.85, 0.15]}
        return mock_classifier

# Global variable to store the loaded pipeline for re-use
BIAS_PIPELINE: Optional[Any] = None
AGENT_NAME = "penny-bias-checker"

# Define the labels for Zero-Shot Classification.
CANDIDATE_LABELS = [
    "neutral and objective", 
    "contains political bias", 
    "uses emotional language", 
    "is factually biased",
]

def _initialize_bias_pipeline():
    """Initializes the bias detection pipeline only once."""
    global BIAS_PIPELINE
    if BIAS_PIPELINE is None:
        print(f"Loading {AGENT_NAME}...")
        BIAS_PIPELINE = load_model_pipeline(AGENT_NAME)
        print(f"Model {AGENT_NAME} loaded.")

_initialize_bias_pipeline()


async def check_bias(text: str) -> Dict[str, Any]:
    """
    Runs zero-shot classification to check for bias in the input text.

    Args:
        text: The string of text to analyze.

    Returns:
        A dictionary containing the classification results (labels and scores).
    """
    global BIAS_PIPELINE

    if not BIAS_PIPELINE:
        _initialize_bias_pipeline()

    try:
        loop = asyncio.get_event_loop()
        
        results = await loop.run_in_executor(
            None, 
            BIAS_PIPELINE, 
            text, 
            CANDIDATE_LABELS,
            multi_label=True 
        )
        
        if results and isinstance(results, dict):
            labels = results.get('labels', [])
            scores = results.get('scores', [])

            analysis = [
                {"label": label, "score": float(score)} 
                for label, score in zip(labels, scores)
            ]
            
            # Find the most likely biased label
            if analysis:
                analysis.sort(key=lambda x: x['score'], reverse=True)
            
            return {"analysis": analysis}
        else:
            return {"analysis": [], "message": "Inference returned unexpected format."}

    except Exception as e:
        print(f"Error during bias detection inference: {e}")
        return {"analysis": [], "message": f"Bias detection service is unavailable: {str(e)}"}