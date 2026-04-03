import re
from pathlib import Path
 
import joblib
from scipy.sparse import csr_matrix, hstack

from .features import (
    CONTACT_TERMS,
    DOCS_TERMS,
    MONEY_TERMS,
    URGENT_TERMS,
    clean_text,
    extract_features,
)

BASE_DIR = Path(__file__).resolve().parent
_MODEL = None
_VECTORIZER = None


def _load_artifacts():
    global _MODEL, _VECTORIZER

    if _MODEL is None or _VECTORIZER is None:
        model_path = BASE_DIR / "job_model.pkl"
        vectorizer_path = BASE_DIR / "tfidf.pkl"

        missing = []
        if not model_path.exists():
            missing.append(str(model_path))
        if not vectorizer_path.exists():
            missing.append(str(vectorizer_path))

        if missing:
            raise FileNotFoundError("Model artifacts not found: " + ", ".join(missing))

        _MODEL = joblib.load(model_path)
        _VECTORIZER = joblib.load(vectorizer_path)

    return _MODEL, _VECTORIZER


# REASON DETECTOR 
def get_reasons(text):
    reasons = []
    t = text.lower()

    if any(x in t for x in MONEY_TERMS):
        reasons.append("Asking for Money / registration fee detected")

    if any(x in t for x in URGENT_TERMS):
        reasons.append("Urgent hiring pressure detected")

    if any(x in t for x in CONTACT_TERMS):
        reasons.append("Unofficial contact method detected")

    if any(x in t for x in DOCS_TERMS):
        reasons.append("Personal documents requested")

    if "no interview" in t or "direct joining" in t:
        reasons.append("No interview process mentioned")

    if "no qualification" in t or "no experience required" in t:
        reasons.append("This job offer appears unusually attractive")

    return reasons


# DETAILS EXTRACTOR
def extract_details(text):
    details = {}

    emails = re.findall(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text)

    phones = re.findall(r"\b\d{10}\b", text)

    websites = re.findall(r"(www\.[^\s]+|https?://[^\s]+)", text)

    company = (
        "Mentioned"
        if any(x in text.lower() for x in ["ltd", "pvt", "corp", "company"])
        else "Not Clear"
    )

    details["company"] = company
    details["email"] = emails[0] if emails else "Not Found"
    details["phone"] = phones[0] if phones else "Not Found"
    details["website"] = websites[0] if websites else "Not Found"

    return details


# MAIN PREDICTION
def predict_job(text):

    # Empty input
    if not text.strip():
        return "Invalid Input", 0, ["Please paste a job post before checking"], {}

    # Too short
    if len(text.split()) < 10:
        return "Invalid Input", 90, ["Job description is too short"], {}

    # Garbage filter
    letters = sum(c.isalpha() for c in text)
    if letters < 40:
        return "Invalid Input", 95, ["Input does not look like a job post"], {}

    avg_word_len = sum(len(w) for w in text.split()) / len(text.split())
    if avg_word_len > 12:
        return "Invalid Input", 95, ["Text looks like random characters"], {}

    cleaned = clean_text(text)

    model, vectorizer = _load_artifacts()

    vec = vectorizer.transform([cleaned])

    extra = extract_features(cleaned)
    extra_sparse = csr_matrix([extra])

    final_input = hstack([vec, extra_sparse], format="csr")

    prob_fake = model.predict_proba(final_input)[0][1]
    risk_score = int(prob_fake * 100)

    reasons = get_reasons(text)

    # Risk boost from rule signals
    risk_score += min(len(reasons) * 15, 45)
    risk_score = min(risk_score, 100)

    # Hard overrides
    if any(x in cleaned for x in ["telegram", "deposit", "pay money"]):
        risk_score = max(risk_score, 90)
        reasons.append("High-risk scam trigger detected")

    # Final decision + reason correction
    if risk_score >= 75:
        result = "Fake"
        final_reasons = reasons

    elif risk_score >= 45:
        result = "Suspicious"
        final_reasons = reasons if reasons else ["Some unusual patterns detected"]

    else:
        result = "Real"
        final_reasons = ["No suspicious patterns detected. Verify before applying."]


    details = extract_details(text)

    return result, risk_score, final_reasons, details
