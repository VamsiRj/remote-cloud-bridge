# adapters/llm/gemini_client.py
"""
Gemini LLM client for generating compliance explanations.
"""
import os
import time
import traceback
from typing import Dict, List, Optional

import google.generativeai as genai

# ----------------- Configuration -----------------
API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY not set")
genai.configure(api_key=API_KEY)

# Allow override via .env, but we'll still validate and fall back if NotFound
ENV_MODEL = (os.getenv("GEMINI_MODEL") or "").strip()
DEFAULT_TEMPERATURE = float(os.getenv("GEMINI_TEMPERATURE", "0.2"))
DEFAULT_MAX_TOKENS = int(os.getenv("GEMINI_MAX_TOKENS", "600"))  # optional, not always used


# ----------------- Utilities -----------------
def backoff_call(fn, *args, retries: int = 3, **kwargs):
    """Call a function with exponential backoff on exceptions."""
    delay = 1.0
    for attempt in range(retries):
        try:
            return fn(*args, **kwargs)
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(delay)
            delay *= 2


def list_available_models() -> List[str]:
    """Return strings like 'gemini-1.0-pro -> [generateContent, ...]' for diagnostics."""
    try:
        names = []
        for m in genai.list_models():
            name = m.name.split("/")[-1]
            methods = getattr(m, "supported_generation_methods", [])
            names.append(f"{name} -> {methods}")
        return names
    except Exception as e:
        return [f"Failed to list models: {e}"]


def _supported_models(require_method="generateContent") -> List[str]:
    """Return only model names that support the required method."""
    try:
        out = []
        for m in genai.list_models():
            name = m.name.split("/")[-1]
            methods = set(getattr(m, "supported_generation_methods", []) or [])
            if require_method in methods:
                out.append(name)
        return out
    except Exception:
        return []


def choose_working_model(preferred: Optional[str] = None) -> str:
    """
    Pick a model that supports generateContent, honoring preferred first if available.
    Good candidates across free-tier:
      - gemini-1.5-flash
      - gemini-1.0-pro
      - gemini-pro (legacy)
    """
    candidates = []
    if preferred:
        candidates.append(preferred)

    # Reasonable fallbacks in order of preference for free-tier
    candidates += ["gemini-1.5-flash", "gemini-1.0-pro", "gemini-pro"]

    supported = set(_supported_models("generateContent"))
    for c in candidates:
        if c in supported:
            return c

    # Last resort: pick anything that supports generateContent
    if supported:
        return list(supported)[0]

    # If nothing is available, raise — the caller will catch and fallback
    raise RuntimeError("No Gemini model with generateContent available to this API key.")


# Resolve a model name at import time; will be used unless you pass model_name explicitly
try:
    RESOLVED_MODEL = choose_working_model(ENV_MODEL or None)
except Exception:
    RESOLVED_MODEL = None  # explain_alert will fallback


# ----------------- Explanation Generation -----------------
def explain_alert_with_policy(
    alert: Dict,
    policy_chunks: List[str],
    txn: Dict,
    policy_meta: Dict,
    model_name: Optional[str] = None,
) -> str:
    """
    Primary explainer using Gemini. If it fails (e.g., rate limits, model not available),
    we fall back to a deterministic template so the demo keeps working.
    
    Args:
        alert: Alert dictionary
        policy_chunks: Relevant policy text chunks from RAG
        txn: Transaction dictionary
        policy_meta: Policy metadata
        model_name: Optional specific model to use
        
    Returns:
        Explanation text in markdown format
    """
    context = "\n\n".join([f"- {c}" for c in (policy_chunks or [])])

    prompt = f"""
You are a senior compliance analyst. Produce a concise, audit-ready explanation.

Return **exactly** this structure in Markdown:

**Summary**
- Policy: {{policy_id}} ({{policy_name}}) v{{policy_version}}
- Alert: {{alert_id}} | Type: {{alert_type}} | Severity: {{severity}} | Confidence: {{confidence}}

**Why it triggered**
- {{one sentence explaining the specific breach; quote the clause if available}}

**Evidence**
- Txn: {{txn_id}} | Vendor: {{vendor_id}} | Amount: {{currency}} {{amount}}
- Initiator: {{initiator_id}} | Approver: {{approver_id}} | Timestamp: {{timestamp}}
- Context: rolling_day_sum={{rolling_sum}} vs approval_limit={{approval_limit}}

**Recommended actions**
- {{bullet 1}}
- {{bullet 2}}
- {{bullet 3}}

Context (Policy candidates):
{context if context else "- (no policy context retrieved)"}

Policy Meta: {policy_meta}

Transaction JSON:
{txn}

Alert JSON:
{alert}
""".strip()

    try:
        chosen = (model_name or RESOLVED_MODEL or choose_working_model(ENV_MODEL or None)).strip()
        model = genai.GenerativeModel(chosen)

        # Keep simple & SDK-agnostic; some versions support generation_config:
        # resp = backoff_call(
        #     model.generate_content,
        #     prompt,
        #     generation_config={"temperature": DEFAULT_TEMPERATURE, "max_output_tokens": DEFAULT_MAX_TOKENS}
        # )
        resp = backoff_call(model.generate_content, prompt)
        return resp.text.strip()
    except Exception as e:
        # Fallback so your demo never blocks
        _ = traceback.format_exc(limit=1)
        return (
            f"[Fallback explanation – LLM unavailable: {type(e).__name__}] "
            f"This alert ({alert.get('type')}) likely violates policy {alert.get('policy_id')}.\n\n"
            f"**Evidence**: {alert.get('explanation')}\n\n"
            f"**Recommended next actions**:\n"
            f"- Validate supporting documents for txn {alert.get('txn_id')}\n"
            f"- Escalate to the approver for revalidation\n"
            f"- Capture reviewer disposition (Valid/False Positive)"
        )


def quick_generate(test_prompt: str = "Hello from Gemini!", model_name: Optional[str] = None) -> str:
    """Small helper to verify basic generation works with the resolved (or chosen) model."""
    try:
        chosen = (model_name or RESOLVED_MODEL or choose_working_model(ENV_MODEL or None)).strip()
        model = genai.GenerativeModel(chosen)
        resp = model.generate_content(test_prompt)
        return f"[{chosen}] {resp.text.strip()}"
    except Exception as e:
        return f"Generation failed: {e}"
