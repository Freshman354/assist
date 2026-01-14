import os
import json
import re

CLIENTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "clients")
SAFE_CLIENT_ID = re.compile(r"^[a-zA-Z0-9_-]{1,50}$")

def get_client_id_from_request(req) -> str:
    default_id = os.getenv("DEFAULT_CLIENT_ID", "default")

    client_id = (req.args.get("client_id") or "").strip()
    if not client_id:
        client_id = (req.headers.get("X-Client-ID") or "").strip()
    if not client_id:
        client_id = default_id

    if not SAFE_CLIENT_ID.match(client_id):
        return default_id

    return client_id

def _client_path(client_id: str) -> str:
    return os.path.join(CLIENTS_DIR, client_id)

def client_exists(client_id: str) -> bool:
    cfg = os.path.join(_client_path(client_id), "config.json")
    faq = os.path.join(_client_path(client_id), "faq.json")
    return os.path.exists(cfg) and os.path.exists(faq)

def load_client_config(client_id: str) -> dict:
    default_id = os.getenv("DEFAULT_CLIENT_ID", "default")

    def read_config(cid: str) -> dict:
        path = os.path.join(_client_path(cid), "config.json")
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        data["client_id"] = cid
        return data

    # try requested
    if client_exists(client_id):
        return read_config(client_id)

    # fallback to default
    if client_exists(default_id):
        data = read_config(default_id)
        data["client_id"] = client_id  # keep requested id for UI pill
        data["welcome_message"] = f"Setup incomplete for client_id='{client_id}'. Please contact support."
        return data

    # if even default is missing, return safe minimal config
    return {
        "client_id": client_id,
        "brand_name": "Support Assistant",
        "logo_url": "",
        "primary_color": "#6d28d9",
        "accent_color": "#22c55e",
        "tone": "friendly",
        "welcome_message": f"Missing config for client_id='{client_id}'. Create clients/{client_id}/config.json",
        "business_hours": {"timezone": "Local", "days": {}},
        "contact": {"whatsapp": "", "email": "", "phone": ""}
    }
