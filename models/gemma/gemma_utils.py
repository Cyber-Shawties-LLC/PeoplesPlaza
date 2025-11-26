# models/gemma/gemma_utils.py

import asyncio
from typing import Dict, Any, Optional

# --- Model Loader Import ---
try:
    from app.model_loader import load_model_pipeline
except ImportError:
    print("Warning: Could not import load_model_pipeline. Using mock function.")
    def load_model_pipeline(agent_name: str):
        print(f"Mocking model load for {agent_name}...")
        def mock_generator(prompt, **kwargs):
             return [{'generated_text': f"Mock LLM response for: {prompt[:50]}...", 'usage': {'prompt_tokens': 10, 'completion_tokens': 50}}]
        return mock_generator

# Global variable to store the loaded pipeline for re-use
GEMMA_PIPELINE: Optional[Any] = None
AGENT_NAME = "penny-core-agent"

def _initialize_gemma_pipeline():
    """Initializes the Gemma pipeline only once."""
    global GEMMA_PIPELINE
    if GEMMA_PIPELINE is None:
        print(f"Loading {AGENT_NAME}...")
        GEMMA_PIPELINE = load_model_pipeline(AGENT_NAME)
        print(f"Model {AGENT_NAME} loaded.")

_initialize_gemma_pipeline()


async def generate_response(
    prompt: str, 
    max_new_tokens: int = 256, 
    temperature: float = 0.7,
) -> Dict[str, Any]:
    """
    Runs text generation using the loaded Gemma pipeline.

    Args:
        prompt: The conversational or instruction prompt.
        max_new_tokens: The maximum number of tokens to generate.
        temperature: Controls randomness in generation.

    Returns:
        A dictionary containing the generated text.
    """
    global GEMMA_PIPELINE

    if not GEMMA_PIPELINE:
        _initialize_gemma_pipeline()

    gen_kwargs = {
        "max_new_tokens": max_new_tokens,
        "temperature": temperature,
        "do_sample": True if temperature > 0.0 else False, 
        "return_full_text": False 
    }

    try:
        loop = asyncio.get_event_loop()
        
        results = await loop.run_in_executor(
            None, 
            GEMMA_PIPELINE, 
            prompt,
            **gen_kwargs
        )
        
        if results and isinstance(results[0], dict) and 'generated_text' in results[0]:
            return {"response": results[0]['generated_text']}
        else:
            return {"response": "Generation failed: Unexpected model output format."}

    except Exception as e:
        print(f"Error during Gemma inference: {e}")
        return {"response": "Gemma service is currently unavailable.", "error": str(e)}