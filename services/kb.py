import os
import json

BASE_DIR = os.path.dirname(os.path.dirname(__file__))  # project root
CLIENTS_DIR = os.path.join(BASE_DIR, "clients")

def _faq_path(client_id: str) -> str:
    return os.path.join(CLIENTS_DIR, client_id, "faq.json")

def load_faqs_for_client(client_id: str) -> list[dict]:
    path = _faq_path(client_id)

    print("Loading FAQs from:", path)

    if not os.path.exists(path):
        # fallback: return empty list (app.py will fallback reply)
        return []


    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Ensure list format
    if isinstance(data, list):
        return data
    return []
