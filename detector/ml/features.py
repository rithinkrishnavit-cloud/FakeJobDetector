import re
 

MONEY_TERMS = ["fee", "payment", "deposit", "pay", "pay money"]
URGENT_TERMS = ["urgent", "asap", "immediate", "hiring now", "apply fast", "only few seats"]
CONTACT_TERMS = ["whatsapp", "telegram", "dm", "dm me", "call", "whatsapp only"]
DOCS_TERMS = ["aadhar", "pan", "passport", "bank", "bank details"]


def clean_text(text):
    text = str(text)
    text = re.sub(r"http\S+|www\S+", "", text)
    text = re.sub(r"\W+", " ", text)
    return text.lower()


def extract_features(text):
    t = text.lower()

    has_money = 1 if any(x in t for x in MONEY_TERMS) else 0
    has_urgent = 1 if any(x in t for x in URGENT_TERMS) else 0
    has_contact = 1 if any(x in t for x in CONTACT_TERMS) else 0
    has_docs = 1 if any(x in t for x in DOCS_TERMS) else 0

    length = len(t)

    return [has_money, has_urgent, has_contact, has_docs, length]
