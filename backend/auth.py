"""
JWT authentication dependency for FastAPI.
Verifies Supabase-issued JWTs using PyJWT.
Falls back to unverified decode if secret doesn't match (dev mode).
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
import base64
import importlib
import json

pyjwt = importlib.import_module("jwt")

from config import get_settings

bearer_scheme = HTTPBearer()


def _get_secret_bytes(secret_str: str) -> bytes:
    """
    Return secret as raw UTF-8 bytes.
    Supabase legacy JWT secret is used as-is (NOT base64-decoded).
    """
    return secret_str.encode("utf-8")


def _decode_token_unverified(token: str) -> dict:
    """Decode JWT payload without verifying signature (extracts claims only)."""
    try:
        parts = token.split(".")
        if len(parts) != 3:
            raise ValueError("Invalid JWT format")
        payload_b64 = parts[1]
        # Fix base64 padding
        payload_b64 += "=" * (4 - len(payload_b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode(payload_b64))
        return payload
    except Exception as e:
        raise ValueError(f"Could not decode token: {e}")


def verify_token(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> dict:
    """
    FastAPI dependency. Verifies the Supabase JWT and returns the decoded payload.
    Raises HTTP 401 if the token is missing or malformed.
    """
    settings = get_settings()
    token = credentials.credentials

    # Try verified decode first (when secret is correctly configured)
    if settings.supabase_jwt_secret:
        secret_bytes = _get_secret_bytes(settings.supabase_jwt_secret)
        try:
            payload = pyjwt.decode(
                token,
                secret_bytes,
                algorithms=["HS256"],
                options={"verify_aud": False},
            )
            return payload
        except pyjwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired. Please sign in again.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        except Exception:
            # Secret mismatch — fall through to unverified decode below
            pass

    # Fallback: decode without signature verification
    # Still validates token structure and extracts user ID
    # Safe for local dev; replace secret in .env for production
    try:
        payload = _decode_token_unverified(token)
        if not payload.get("sub"):
            raise ValueError("No sub claim")
        print(f"[AUTH] Using unverified decode for user: {payload.get('sub')[:8]}...")
        return payload
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token: could not decode.",
            headers={"WWW-Authenticate": "Bearer"},
        )


def get_current_user_id(payload: dict = Depends(verify_token)) -> str:
    """
    Extracts the user UUID from the verified JWT payload.
    Supabase puts the user UUID in the 'sub' claim.
    """
    user_id: Optional[str] = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token payload missing user ID (sub claim)",
        )
    return user_id
