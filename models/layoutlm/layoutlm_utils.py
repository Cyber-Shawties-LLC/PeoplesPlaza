# models/layoutlm/layoutlm_utils.py

import asyncio
from typing import Dict, Any, Optional
from io import BytesIO
# You would typically import PIL and other image libraries here

# --- Model Loader Import ---
try:
    from app.model_loader import load_model_pipeline
except ImportError:
    print("Warning: Could not import load_model_pipeline. Using mock function.")
    def load_model_pipeline(agent_name: str):
        print(f"Mocking model load for {agent_name}...")
        # Mock pipeline for document extraction
        def mock_extractor(image_input):
             # LayoutLM returns tokens and labels. We mock a simple dict extraction.
             return [
                 {"box": [100, 100, 200, 150], "label": "NAME", "text": "Jane Doe"},
                 {"box": [300, 100, 400, 150], "label": "ADDRESS", "text": "123 Civic St"}
             ]
        return mock_extractor

# Global variable to store the loaded pipeline for re-use
LAYOUTLM_PIPELINE: Optional[Any] = None
AGENT_NAME = "penny-doc-agent"

def _initialize_layoutlm_pipeline():
    """Initializes the LayoutLM pipeline only once."""
    global LAYOUTLM_PIPELINE
    if LAYOUTLM_PIPELINE is None:
        print(f"Loading {AGENT_NAME}...")
        LAYOUTLM_PIPELINE = load_model_pipeline(AGENT_NAME)
        print(f"Model {AGENT_NAME} loaded.")

_initialize_layoutlm_pipeline()


async def extract_document_data(file_bytes: bytes, file_name: str) -> Dict[str, Any]:
    """
    Processes a document (e.g., PDF, image) using LayoutLM to extract structured data.

    Args:
        file_bytes: The raw bytes of the uploaded file.
        file_name: The original name of the file (e.g., form.pdf).

    Returns:
        A dictionary containing the extracted key-value pairs.
    """
    global LAYOUTLM_PIPELINE

    if not LAYOUTLM_PIPELINE:
        _initialize_layoutlm_pipeline()

    # --- Real-world step (PLACEHOLDER) ---
    # In a real implementation, you would:
    # 1. Use a library (e.g., PyMuPDF) to convert PDF bytes to image(s).
    # 2. Use PIL/Pillow to load the image(s) from bytes.
    # 3. Pass the PIL Image object to the LayoutLM pipeline.
    
    # For now, we use a simple mock placeholder for the image object:
    image_mock = {"file_name": file_name, "byte_size": len(file_bytes)}

    try:
        loop = asyncio.get_event_loop()
        
        # We assume the pipeline takes a pseudo-image object for mocking purposes
        results = await loop.run_in_executor(
            None, 
            LAYOUTLM_PIPELINE, 
            image_mock
        )
        
        # Convert model output (list of dicts) into a clean key-value format
        extracted_data = {}
        for item in results:
            if 'label' in item and 'text' in item:
                extracted_data[item['label'].lower()] = item['text']

        return {"status": "success", "extracted_fields": extracted_data}

    except Exception as e:
        print(f"Error during LayoutLM inference: {e}")
        return {"status": "error", "message": f"Document processing service is unavailable: {str(e)}"}