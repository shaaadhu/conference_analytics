"""Turn aggregated dashboard numbers into a short plain-English summary using the Gemini API.

Only aggregated numbers are sent to the API (no names, emails or other personal data).
If no API key is set, or the call fails, a rule-based summary is returned instead.
"""
import json
import os

from dotenv import load_dotenv

import analytics as an

load_dotenv()

PROMPT = """You are an analyst writing for a conference organising committee.
Using ONLY the JSON facts below, write a summary of at most 5 sentences in plain English.
Mention the most important numbers, one notable pattern, and one suggested action.
Do not invent any number that is not in the facts. Do not use bullet points.

Facts:
{facts}
"""


def build_facts(year=0) -> dict:
    """Collect small, aggregated facts from the database."""
    k = an.kpis(year)
    reg = an.registrations_by_month(year)
    sub = an.acceptance_by_subtheme(year)
    rev = an.reviewer_workload(year)
    status = an.abstract_status(year)
    facts = {
        "period": "all years" if year == 0 else str(year),
        "registrations": int(k.registered),
        "authors_submitted": int(k.submitted),
        "authors_accepted": int(k.accepted),
        "acceptance_rate_pct": round(k.accepted / k.submitted * 100, 1) if k.submitted else None,
        "abstract_status_counts": dict(zip(status["status"], status["total"].astype(int))),
        "avg_reviewer_completion_pct": round(float(rev["completion_%"].mean()), 1) if len(rev) else None,
    }
    if len(reg):
        peak = reg.loc[reg["registrations"].idxmax()]
        facts["peak_registration_month"] = {"month": peak["month"], "registrations": int(peak["registrations"])}
    if len(sub):
        facts["highest_acceptance_subtheme"] = {"name": sub.iloc[0]["sub_theme"],
                                                "rate_pct": float(sub.iloc[0]["acceptance_rate_%"])}
        facts["lowest_acceptance_subtheme"] = {"name": sub.iloc[-1]["sub_theme"],
                                               "rate_pct": float(sub.iloc[-1]["acceptance_rate_%"])}
    return facts


def fallback_summary(f: dict) -> str:
    """Rule-based summary used when the AI call is unavailable."""
    return (f"For {f['period']}, there were {f['registrations']} registrations and "
            f"{f['authors_submitted']} authors submitted abstracts, of whom {f['authors_accepted']} "
            f"were accepted (acceptance rate {f['acceptance_rate_pct']}%).")


def generate_summary(year=0) -> tuple[str, str]:
    """Return (summary_text, source) where source is 'gemini' or 'fallback (reason)'."""
    facts = build_facts(year)
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        return fallback_summary(facts), "fallback (no GEMINI_API_KEY set)"
    try:
        from google import genai
        client = genai.Client(api_key=key)
        model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        resp = client.models.generate_content(model=model, contents=PROMPT.format(facts=json.dumps(facts, indent=2)))
        text = (resp.text or "").strip()
        if not text:
            return fallback_summary(facts), "fallback (empty AI response)"
        return text, "gemini"
    except Exception as e:  # network, quota, wrong model name, etc.
        return fallback_summary(facts), f"fallback ({type(e).__name__}: {str(e)[:300]})"