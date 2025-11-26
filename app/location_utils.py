# app/location_utils.py

import re
import json
import os
from typing import Dict, Any

# Define the base paths for data files
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE_DIR, 'data')
EVENTS_PATH = os.path.join(DATA_PATH, 'events')
RESOURCES_PATH = os.path.join(DATA_PATH, 'resources')


# ============================================================
# REAL CITIES PENNY SUPPORTS (from your data/resources folder)
# ============================================================

# Note: The tenant_id format is already set as cityname_state (e.g., "atlanta_ga")
REAL_CITY_PATTERNS = {
    # ATLANTA, GA
    "atlanta": "atlanta_ga",
    "atl": "atlanta_ga",
    "atlanta, ga": "atlanta_ga",
    "city of atlanta": "atlanta_ga",

    # BIRMINGHAM, AL
    "birmingham": "birmingham_al",
    "birmingham, al": "birmingham_al",
    "city of birmingham": "birmingham_al",

    # CHESTERFIELD, VA
    "chesterfield": "chesterfield_va",
    "chesterfield county": "chesterfield_va",
    "chesterfield, va": "chesterfield_va",

    # EL PASO, TX
    "el paso": "el_paso_tx",
    "el paso, tx": "el_paso_tx",
    "city of el paso": "el_paso_tx",

    # PROVIDENCE, RI
    "providence": "providence_ri",
    "providence, ri": "providence_ri",
    "city of providence": "providence_ri",

    # SEATTLE, WA
    "seattle": "seattle_wa",
    "seattle, wa": "seattle_wa",
    "city of seattle": "seattle_wa",
}
 
# ============================================================
# ZIP CODE DETECTION (for future expansion)
# ============================================================

ZIP_PATTERN = re.compile(r"\b\d{5}\b")

# ============================================================
# MAIN CITY EXTRACTION LOGIC
# ============================================================

def extract_city_name(text: str) -> str:
    """
    Extracts REAL tenant ID (e.g., 'atlanta_ga') from user input. 
    Returns the tenant ID or a placeholder string.
    """

    if not text:
        return "unknown"

    lowered = text.lower().strip()

    # 1. Match explicit real city patterns
    for pattern, tenant_id in REAL_CITY_PATTERNS.items():
        # Note: This is an exact match for the tenant_id in the dictionary. 
        # For tool_agent.py to work, it MUST return the tenant_id.
        if pattern in lowered:
            return tenant_id

    # 2. Detect ZIP codes (placeholder for real ZIP → city mapping later)
    if ZIP_PATTERN.search(lowered):
        return "zip_detected"

    # 3. Detect "near me" or user location-needed phrases
    if any(phrase in lowered for phrase in ["near me", "my area", "my city", "my neighborhood"]):
        return "user_location_needed"

    return "unknown"


# ============================================================
# DATA LOADING UTILITIES (New)
# ============================================================

def load_city_data(directory: str, tenant_id: str) -> Dict[str, Any]:
    """
    Generic utility to load a JSON file for a given tenant ID from a specified directory.
    
    Args:
        directory: The base path (EVENTS_PATH or RESOURCES_PATH).
        tenant_id: The ID of the city (e.g., 'atlanta_ga').
        
    Returns:
        The content of the JSON file as a dictionary.
        
    Raises:
        FileNotFoundError: If the expected JSON file is missing.
    """
    # File name structure is assumed to be {tenant_id}.json
    file_path = os.path.join(directory, f'{tenant_id}.json')
    
    if not os.path.exists(file_path):
        # We raise FileNotFoundError which tool_agent.py is ready to catch
        raise FileNotFoundError(f"Data file not found at: {file_path}")

    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)

def load_city_events(tenant_id: str) -> Dict[str, Any]:
    """Loads structured event data for a given tenant ID."""
    # Note: This function name must match the import in tool_agent.py
    return load_city_data(EVENTS_PATH, tenant_id)

def load_city_resources(tenant_id: str) -> Dict[str, Any]:
    """Loads civic resource data for a given tenant ID."""
    # Note: This function name must match the import in tool_agent.py
    return load_city_data(RESOURCES_PATH, tenant_id)


# ============================================================
# NORMALIZATION HELPER
# ============================================================

def normalize_location_name(text: str) -> str:
    """Normalize location names into a consistent format."""
    # Removes spaces and hyphens
    return re.sub(r"[\s\-]+", "", text.lower().strip())