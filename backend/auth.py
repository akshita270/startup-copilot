"""
JWT authentication dependency for FastAPI.
Verifies Supabase-issued JWTs. Supports both RS256 (via JWKS) and HS256.
"""
import base64
import importlib
from functools import lru_cache
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

pyjwt = importlib.import_module("jwt")

from config import get_settings

bearer_scheme = HTTPBearer()


@lru_cache(maxsize=1)
def _jwks_client(supabase_url: str):
    return pyjwt.PyJWKClient(f"{supabase_url}/auth/v1/.well-known/jwks.json")


def verify_token(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> dict:
    settings = get_settings()
    token = credentials.credentials

    # Attempt 1: RS256/asymmetric via Supabase JWKS endpoint
    jwks_err = ""
    try:
        client = _jwks_client(settings.supabase_url)
        signing_key = client.get_signing_key_from_jwt(token)
        payload = pyjwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256", "RS384", "RS512", "ES256"],
            options={"verify_aud": False},
        )
        return payload
    except pyjwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired. Please sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except Exception as e:
        jwks_err = str(e)

    # Attempt 2: HS256/symmetric with JWT secret from .env
    if not settings.supabase_jwt_secret:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="JWT secret not configured. Set SUPABASE_JWT_SECRET in .env",
        )

    # Supabase JWT secret is base64-encoded in the dashboard
    try:
        secret_bytes = base64.b64decode(settings.supabase_jwt_secret)
    except Exception:
        secret_bytes = settings.supabase_jwt_secret.encode("utf-8")

    try:
        payload = pyjwt.decode(
            token,
            secret_bytes,
            algorithms=["HS256", "HS384", "HS512"],
            options={"verify_aud": False},
        )
        return payload
    except pyjwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired. Please sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except Exception as e:
        import structlog; structlog.get_logger().warning("auth.failed", jwks_error=jwks_err, hmac_error=str(e))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )


def get_current_user_id(payload: dict = Depends(verify_token)) -> str:
    user_id: Optional[str] = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token payload missing user ID (sub claim)",
        )
    return user_id
