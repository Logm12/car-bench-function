import os
import json
from typing import List, Dict, Any, Optional

def load_mock_data(category: str, filename: str) -> List[Dict[str, Any]]:
    """
    Loads a JSONL file from tests/fixtures/mock_data/.
    """
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    filepath = os.path.join(base_dir, "tests", "fixtures", "mock_data", category, filename)
    
    if not os.path.exists(filepath):
        print(f"Warning: Mock data file not found at {filepath}")
        return []
        
    data = []
    with open(filepath, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                try:
                    data.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return data

def find_mock_item(category: str, filename: str, **kwargs) -> Optional[Dict[str, Any]]:
    """
    Searches a JSONL file for the first item matching all provided kwargs.
    If no kwargs are provided, returns the first item.
    """
    items = load_mock_data(category, filename)
    if not items:
        return None
        
    if not kwargs:
        return items[0]
        
    for item in items:
        match = True
        for key, value in kwargs.items():
            # Basic fuzzy matching for strings, exact matching for others
            if isinstance(value, str) and isinstance(item.get(key), str):
                if value.lower() not in item.get(key, "").lower():
                    match = False
                    break
            else:
                if item.get(key) != value:
                    match = False
                    break
        if match:
            return item
            
    return None
