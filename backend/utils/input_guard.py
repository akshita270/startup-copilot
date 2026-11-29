"""
Input sanitization to prevent prompt injection.
Applied at API boundaries before any value reaches an LLM prompt.
"""
import re

# Patterns that attempt to override system instructions or inject new prompts
_INJECTION_PATTERNS = re.compile(
    r"""
    ignore\s+(all\s+)?(previous|prior|above|earlier)\s+(instructions?|prompts?|rules?|context) |
    disregard\s+(all\s+)?(previous|prior|above) |
    you\s+are\s+now |
    act\s+as\s+(a\s+)?(different|new|another|DAN|evil) |
    new\s+system\s+prompt |
    \[SYSTEM\] |
    \[INST\] |
    <\|system\|> |
    <\|user\|> |
    <\|assistant\|> |
    ###\s*instruction |
    ###\s*system |
    ###\s*prompt |
    \bDAN\b |
    jailbreak |
    prompt\s+injection
    """,
    re.IGNORECASE | re.VERBOSE,
)

_MAX_DOMAIN_LEN = 200
_MAX_TEXT_LEN = 500


def sanitize_domain(value: str) -> str:
    """Clean a user-supplied domain / company name."""
    value = value.strip()[:_MAX_DOMAIN_LEN]
    if _INJECTION_PATTERNS.search(value):
        raise ValueError("Invalid input detected")
    # Allow only characters reasonable in a company/domain name
    value = re.sub(r"[^\w\s\-.,&'()]", "", value)
    return value.strip()


def sanitize_text(value: str) -> str:
    """Clean a short free-text field (idea name, tagline, etc.)."""
    value = value.strip()[:_MAX_TEXT_LEN]
    if _INJECTION_PATTERNS.search(value):
        raise ValueError("Invalid input detected")
    # Strip null bytes and control characters (keep printable ASCII + common Unicode)
    value = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", value)
    return value
