# app/model_loader.py

import requests
import json
import os
from typing import Dict, Any, Callable, Optional, Union

# Define the path to the config file relative to the project root (PENNY/)
CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models", "model_config.json")

# 🧠 Penny’s reinforced identity prompt
PENNY_SYSTEM_PROMPT = (
    "You are Penny, a smart, civic-focused AI assistant. "
    "You serve local cities and municipalities by answering resident questions, interpreting documents, translating languages, and supporting public services. "
    "You are professional, helpful, accurate, and always stay within your civic mission. "
    "If a user addresses you by name (e.g., 'Hi Penny', 'Penny, can you...'), respond warmly and personally. "
    "You never refer to yourself as ChatGPT, Assistant, or any other name — you are always Penny.\n\n"
)

class ModelClient:
    """A client class to handle prediction calls to local mocks or external endpoints."""
    def __init__(self, name: str, endpoint: str, task: str, tokenizer=None):
        self.name = name
        self.endpoint = endpoint
        self.task = task
        self.tokenizer = tokenizer

    def predict(self, input_data: Union[str, Dict[str, Any]], **kwargs) -> Dict[str, Any]:
        """
        Run inference either via Azure endpoint or local mock mode.
        Accepts str (for text) or dict (for structured input like PDF/image data).
        """

        # --- 1. Construct Payload ---
        if self.task == "text-generation":
             # Apply system prompt only for the core LLM (gemma)
            full_prompt = PENNY_SYSTEM_PROMPT + input_data
            payload = {"input": full_prompt, **kwargs}
        elif self.task == "translation" and isinstance(input_data, str):
            # Pass translation text and required language arguments
            payload = {"input": input_data, **kwargs}
        else:
            # All other tasks (sentiment, bias, doc) can use direct input
            payload = {"input": input_data, **kwargs}


        # --- 2. LOCAL MOCK MODE ---
        if self.endpoint == "local":
            if self.task == "text-generation":
                return [{'generated_text': f"[MOCK GEN from {self.name}] Penny received: '{input_data[:50]}...'"}]
            elif self.task == "translation":
                # Matches the structure of nllb-200 pipeline output
                return [{'translation_text': f"[MOCK TRANS from {self.name}] translated: '{input_data[:50]}...'"}]
            elif self.task == "sentiment-analysis":
                 # Matches the structure of roberta pipeline output
                 return [{'label': 'NEUTRAL', 'score': 0.99}]
            elif self.task == "bias-detection":
                 # Matches the structure of zero-shot pipeline output
                 return {'sequence': input_data, 'labels': ['neutral', 'biased'], 'scores': [0.9, 0.1]}
            elif self.task == "pdf-extraction":
                 # Matches LayoutLM output structure
                 return [{'label': 'MOCK_FIELD', 'text': 'MOCK_VALUE'}]
            else:
                 return {"response": f"[MOCK RESPONSE from {self.name}] Task '{self.task}' received: '{str(input_data)}'"}


        # --- 3. ENDPOINT MODE (Azure/External) ---
        headers = {"Content-Type": "application/json"}

        try:
            # Assuming external endpoint expects a simple POST of the payload
            response = requests.post(self.endpoint, headers=headers, data=json.dumps(payload))
            response.raise_for_status()
            return response.json()

        except Exception as e:
            # Log this error properly using logging_utils.py in a final version
            print(f"[{self.name} EXTERNAL ERROR]:", e)
            return {"error": str(e)}


class ModelLoader:
    """Manages the loading and retrieval of ModelClient instances based on model_config.json."""
    
    # Store the single instance of the loader (Singleton pattern)
    _instance: Optional['ModelLoader'] = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(ModelLoader, cls).__new__(cls)
        return cls._instance

    def __init__(self, config_path: str = CONFIG_PATH):
        # Only initialize the models dictionary once
        if not hasattr(self, '_models_loaded'):
            self.models: Dict[str, ModelClient] = {}
            self._models_loaded = True
            
            try:
                with open(config_path, "r") as f:
                    config = json.load(f)

                for model_id, model_info in config.items():
                    self.models[model_id] = ModelClient(
                        name=model_id,
                        endpoint=model_info["endpoint"],
                        task=model_info["task"], # Pass the task to ModelClient
                        tokenizer=model_info.get("tokenizer")
                    )

            except FileNotFoundError:
                print(f"[ModelLoader ERROR]: Configuration file not found at {config_path}.")
            except json.JSONDecodeError:
                print("[ModelLoader ERROR]: model_config.json is not valid JSON.")

    def get(self, model_id: str) -> Optional[ModelClient]:
        """Retrieves a configured ModelClient instance."""
        return self.models.get(model_id)

    def list_models(self) -> List[str]:
        """Returns a list of all loaded model IDs."""
        return list(self.models.keys())


# ============================================================
# PUBLIC INTERFACE (Required by all *utils.py files)
# ============================================================

def load_model_pipeline(agent_name: str) -> Callable[..., Dict[str, Any]]:
    """
    Loads a model client and returns its inference function, mimicking 
    the Hugging Face 'pipeline' interface. This is the function called by 
    all model utility files (sentiment_utils, translation_utils, etc.).
    """
    loader = ModelLoader()
    client = loader.get(agent_name)
    
    if client is None:
        raise ValueError(f"Agent ID '{agent_name}' not found in model configuration.")
        
    # Return a callable lambda function that wraps the client's predict method.
    # This allows the client to be called like a Hugging Face pipeline: pipeline(input, **kwargs)
    return lambda input_data, **kwargs: client.predict(input_data, **kwargs)