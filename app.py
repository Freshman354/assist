import os
import time
import logging
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from dotenv import load_dotenv
from services.ai_gemini import gemini_generate_reply


from services.tenant import get_client_id_from_request, load_client_config
from services.kb import load_faqs_for_client
from services.matcher import match_faq, build_fallback_reply, business_hours_reply, contact_us_reply

load_dotenv()

app = Flask(__name__, static_folder="static", template_folder="templates")
app.secret_key = os.getenv("SECRET_KEY", "change-me")

@app.get("/api/debug/faqs")
def api_debug_faqs():
    client_id = get_client_id_from_request(request)
    faqs = load_faqs_for_client(client_id)
    return jsonify({
        "client_id": client_id,
        "faq_count": len(faqs),
        "faq_ids": [f.get("id") for f in faqs[:20]],
        "first_item": faqs[0] if faqs else None
    })

# ----------------------------
# Logging (simple + useful)
# ----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)
logger = logging.getLogger("whitelabel-faq-bot")

# ----------------------------
# CORS (embedding friendly)
# ----------------------------
allowed_origins = os.getenv("CORS_ALLOWED_ORIGINS", "*")
origins = "*" if allowed_origins.strip() == "*" else [o.strip() for o in allowed_origins.split(",") if o.strip()]
CORS(app, resources={r"/api/*": {"origins": origins}}, supports_credentials=False)

# ----------------------------
# Basic in-memory rate limit (simple)
# For production, consider Flask-Limiter (see checklist)
# ----------------------------
RATE_LIMIT_WINDOW_SECONDS = 60
RATE_LIMIT_MAX_REQUESTS = 60  # per IP per window
_ip_hits = {}  # { ip: [(timestamp), ...] }

def is_rate_limited(ip: str) -> bool:
    now = time.time()
    hits = _ip_hits.get(ip, [])
    hits = [t for t in hits if (now - t) <= RATE_LIMIT_WINDOW_SECONDS]
    if len(hits) >= RATE_LIMIT_MAX_REQUESTS:
        _ip_hits[ip] = hits
        return True
    hits.append(now)
    _ip_hits[ip] = hits
    return False

# ----------------------------
# Frontend page (embed-friendly)
# It reads ?client_id=... and loads branding via /api/config
# ----------------------------
@app.get("/")
def home():
    return render_template("index.html")

@app.get("/api/embed")
def api_embed():
    client_id = get_client_id_from_request(request)
    base_url = request.host_url.rstrip("/")
    snippet = (
        f"<iframe "
        f"src='{base_url}/?client_id={client_id}' "
        f"style='width:100%;height:700px;border:0;border-radius:16px;' "
        f"loading='lazy' "
        f"title='Support Chat'></iframe>"
    )
    return jsonify({"client_id": client_id, "embed_iframe": snippet})

# ----------------------------
# Get client config for UI branding
# ----------------------------
@app.get("/api/config")
def api_config():
    client_id = get_client_id_from_request(request)
    config = load_client_config(client_id)
    # Only return safe public fields
    public_config = {
        "client_id": config.get("client_id", client_id),
        "brand_name": config.get("brand_name", "Support Assistant"),
        "logo_url": config.get("logo_url", ""),
        "primary_color": config.get("primary_color", "#6d28d9"),
        "accent_color": config.get("accent_color", "#22c55e"),
        "tone": config.get("tone", "friendly"),
        "business_hours": config.get("business_hours", {}),
        "contact": config.get("contact", {}),
        "welcome_message": config.get("welcome_message", "Hi! How can I help you today?"),
    }
    return jsonify(public_config)

# ----------------------------
# Chat endpoint
# ----------------------------
@app.post("/api/chat")
def api_chat():
    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown").split(",")[0].strip()
    if is_rate_limited(ip):
        return jsonify({"reply": "You’re sending messages too quickly. Please wait a moment and try again."}), 429

    client_id = get_client_id_from_request(request)
    config = load_client_config(client_id)

    payload = request.get_json(silent=True) or {}
    message = (payload.get("message") or "").strip()

    if not message:
        return jsonify({"reply": "Please type a message so I can help."}), 400

    faqs = load_faqs_for_client(client_id)

    # Canned intents (business hours / contact us)
    low = message.lower()
    if any(k in low for k in ["business hours", "opening hours", "open hours", "hours", "are you open", "when are you open"]):
        return jsonify({"reply": business_hours_reply(config)})

    if any(k in low for k in ["contact", "contact us", "email", "phone", "whatsapp", "call", "support", "talk to someone", "agent", "human"]):
        return jsonify({"reply": contact_us_reply(config)})

    # FAQ matching
    matched = match_faq(message, faqs)
    if matched:
        return jsonify({"reply": matched["answer"]})

    # Gemini fallback (OFF by default unless GEMINI_API_KEY set)
    ai_reply = gemini_generate_reply(message, config, faqs)
    if ai_reply:
        return jsonify({"reply": ai_reply})

    # Final fallback (no AI)
    return jsonify({"reply": build_fallback_reply(config)})


# ----------------------------
# Error handling (don’t leak internals)
# ----------------------------
@app.errorhandler(Exception)
def handle_exception(e):
    logger.exception("Unhandled error: %s", e)
    return jsonify({"reply": "Sorry — something went wrong on our side. Please try again."}), 500

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
