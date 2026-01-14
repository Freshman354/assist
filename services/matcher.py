import re
from datetime import datetime

def normalize(text: str) -> str:
    text = (text or "").lower().strip()
    text = re.sub(r"[^a-z0-9\s]", " ", text)   # remove punctuation
    text = re.sub(r"\s+", " ", text).strip()  # collapse spaces
    return text

def _score_match(message: str, triggers: list[str]) -> int:
    msg = normalize(message)
    msg_words = set(msg.split())

    score = 0
    for t in triggers:
        trig = normalize(t)
        if not trig:
            continue

        # exact substring match (strong)
        if trig in msg:
            score += 3
            continue

        # word overlap (weaker)
        trig_words = set(trig.split())
        overlap = len(trig_words.intersection(msg_words))
        if overlap >= 2:
            score += 2
        elif overlap == 1:
            score += 1

    return score

def match_faq(message: str, faqs: list[dict]) -> dict | None:
    best = None
    best_score = 0

    for item in faqs:
        triggers = item.get("triggers", [])
        score = _score_match(message, triggers)
        if score > best_score:
            best_score = score
            best = item

    # Slightly more forgiving threshold
    if best and best_score >= 2:
        return best
    return None

def build_fallback_reply(config: dict) -> str:
    tone = (config.get("tone") or "friendly").lower()
    brand = config.get("brand_name", "Support Assistant")
    if tone == "formal":
        return f"I’m sorry — I couldn’t find that in {brand}’s FAQ. Try rephrasing, or type “contact” to reach support."
    return "Hmm — I’m not sure yet. Try rephrasing your question, or type **contact** to reach support."

def business_hours_reply(config: dict) -> str:
    hours = config.get("business_hours", {})
    tz = hours.get("timezone", "Local time")
    days = hours.get("days", {})
    now = datetime.now()
    weekday = ["mon","tue","wed","thu","fri","sat","sun"][now.weekday()]
    today = days.get(weekday, "Closed")

    lines = []
    lines.append("🕒 **Business Hours**")
    lines.append(f"Timezone: **{tz}**")
    lines.append("")
    lines.append(f"Today: **{today}**")
    lines.append("")
    lines.append("**Weekly schedule:**")
    order = [("mon","Mon"),("tue","Tue"),("wed","Wed"),("thu","Thu"),("fri","Fri"),("sat","Sat"),("sun","Sun")]
    for k, label in order:
        lines.append(f"- {label}: {days.get(k, 'Closed')}")
    return "\n".join(lines)

def contact_us_reply(config: dict) -> str:
    contact = config.get("contact", {})
    email = contact.get("email", "")
    whatsapp = contact.get("whatsapp", "")
    phone = contact.get("phone", "")

    lines = []
    lines.append("📩 **Contact Us**")
    if whatsapp:
        lines.append(f"- WhatsApp: **{whatsapp}**")
    if phone:
        lines.append(f"- Phone: **{phone}**")
    if email:
        lines.append(f"- Email: **{email}**")
    if not any([whatsapp, phone, email]):
        lines.append("- Please ask the site owner to add contact details in the client config.")
    lines.append("")
    lines.append("Tip: Type **agent** if you want a human.")
    return "\n".join(lines)
