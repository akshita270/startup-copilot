"""
Robust JSON parser for LLM outputs.
Handles truncated JSON, trailing commas, unescaped characters, etc.
"""
import json
import re


def extract_and_parse_json(raw: str):
    """
    Try multiple strategies to extract valid JSON from LLM output.
    """
    # Strategy 1: Strip markdown fences
    cleaned = re.sub(r"```(?:json)?|```", "", raw).strip()

    # Strategy 2: Direct parse
    try:
        return json.loads(cleaned)
    except Exception:
        pass

    # Strategy 3: Find outermost { } block
    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if match:
        candidate = match.group(0)
        try:
            return json.loads(candidate)
        except Exception:
            # Strategy 4: Fix trailing commas
            fixed = fix_trailing_commas(candidate)
            try:
                return json.loads(fixed)
            except Exception:
                pass
            # Strategy 5: Truncated JSON — try to close it
            closed = close_truncated_json(fixed)
            try:
                return json.loads(closed)
            except Exception:
                pass

    # Strategy 6: Find outermost [ ] block (for arrays)
    match = re.search(r"\[.*\]", cleaned, re.DOTALL)
    if match:
        candidate = match.group(0)
        try:
            return json.loads(candidate)
        except Exception:
            fixed = fix_trailing_commas(candidate)
            try:
                return json.loads(fixed)
            except Exception:
                pass

    # Strategy 7: json-repair — handles unescaped quotes, truncation, etc.
    try:
        from json_repair import repair_json
        repaired = repair_json(cleaned, return_objects=True)
        if isinstance(repaired, (dict, list)) and repaired:
            return repaired
    except Exception:
        pass

    raise ValueError(f"Could not parse JSON from response. Raw (first 400 chars): {raw[:400]}")


def fix_trailing_commas(s: str) -> str:
    """Remove trailing commas before ] or }"""
    s = re.sub(r",\s*(\})", r"\1", s)
    s = re.sub(r",\s*(\])", r"\1", s)
    return s


def close_truncated_json(s: str) -> str:
    """
    Attempt to close a truncated JSON string by counting
    open braces/brackets and appending closing ones.
    """
    # Remove the last incomplete key-value pair
    # Find the last complete comma-separated item
    s = s.rstrip()
    if s.endswith(","):
        s = s[:-1]

    # Count open structures
    open_braces   = s.count("{") - s.count("}")
    open_brackets = s.count("[") - s.count("]")

    # Close in reverse order
    closing = ""
    closing += "]" * max(0, open_brackets)
    closing += "}" * max(0, open_braces)

    return s + closing
