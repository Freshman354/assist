import os
import logging

logger = logging.getLogger("whitelabel-faq-bot")

def gemini_enabled() -> bool:
    return bool(os.getenv("GEMINI_API_KEY", "").strip())

def gemini_generate_reply(user_message: str, config: dict, faqs: list[dict]) -> str | None:
    """
    Returns a Gemini-generated reply ONLY if GEMINI_API_KEY is set.
    Otherwise returns None (OFF by default).
    """
    if not gemini_enabled():
        return None

    try:
        import google.generativeai as genai
    except Exception as e:
        logger.warning("Gemini library not available: %s", e)
        return None

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
    max_tokens = int(os.getenv("GEMINI_MAX_OUTPUT_TOKENS", "180"))
    temperature = float(os.getenv("GEMINI_TEMPERATURE", "0.3"))

    if not api_key:
        return None

    genai.configure(api_key=api_key)

    brand = config.get("brand_name", "Support Assistant")
    tone = (config.get("tone") or "friendly").lower()
    contact = config.get("contact", {})
    email = contact.get("email", "")
    whatsapp = contact.get("whatsapp", "")
    phone = contact.get("phone", "")

    # Keep context small: send only top few FAQs (titles + short answers)
    # so the model doesn't hallucinate as much.
    compact_faqs = []
    for item in faqs[:12]:
        q = (item.get("question") or "").strip()
        a = (item.get("answer") or "").strip()
        if q and a:
            if len(a) > 280:
                a = a[:280] + "..."
            compact_faqs.append(f"- Q: {q}\n  A: {a}")
    faq_block = "\n".join(compact_faqs) if compact_faqs else "- (No FAQs loaded)"

    # Tone guidance
    if tone == "formal":
        style_rules = "Write in a professional, formal tone. Be concise."
    else:
        style_rules = "Write in a friendly, helpful tone. Be concise."

    system_instructions = f"""
You are {brand}'s customer support assistant.

IMPORTANT RULES:
- Use ONLY the FAQ info below as your source of truth.
- If the question is not answered by the FAQs, say you’re not sure and suggest contacting support.
- Do NOT invent pricing, policies, or guarantees.
- Keep replies short (2–6 lines). Use simple language.
- If user asks to contact support, provide the contact info.

CONTACT INFO:
- WhatsApp: {whatsapp}
- Phone: {phone}
- Email: {email}

FAQ KNOWLEDGE BASE:
{faq_block}

STYLE:
{style_rules}
""".strip()

    prompt = f"""
User question: {user_message}

Answer:
""".strip()

    try:
        model = genai.GenerativeModel(model_name)
        resp = model.generate_content(
            [system_instructions, prompt],
            generation_config={
                "temperature": temperature,
                "max_output_tokens": max_tokens
            }
        )

        text = (resp.text or "").strip()
        if not text:
            return None

        # Final safety: if the model starts inventing, push to contact
        # (light heuristic)
        banned = ["as an ai", "i cannot browse", "i don't have access to"]
        if any(b in text.lower() for b in banned):
            return None

        return text

    except Exception as e:
        logger.exception("Gemini fallback failed: %s", e)
        return None
