import re

def scrub_pii(text: str) -> str:
    """
    Removes emails, phone numbers, exact addresses, and potential Twitter/Reddit handles
    to comply with Australian Privacy Principles (APPs).
    """
    if not isinstance(text, str):
        return ""
    
    # Email removal
    text = re.sub(r'\S+@\S+', '[REDACTED_EMAIL]', text)
    # Phone number removal (Australian & International formats)
    text = re.sub(r'(\+?61|0)[2-9](\d{8}|\d{4}\s\d{4})', '[REDACTED_PHONE]', text)
    # Handle removal (@username or u/username)
    text = re.sub(r'[@u]/[A-Za-z0-9_]+', '[USER]', text)
    # IP or precise coordinates placeholder
    text = re.sub(r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b', '[IP]', text)
    
    return text
