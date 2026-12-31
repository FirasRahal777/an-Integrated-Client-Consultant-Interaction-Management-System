"""Password hashing (Argon2id) and token-based access control."""
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, InvalidHashError
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

# Without JWT_SECRET a random key is used, so sessions end when the server restarts.
JWT_SECRET = os.getenv("JWT_SECRET") or secrets.token_hex(32)
TOKEN_LIFETIME = timedelta(hours=8)

_hasher = PasswordHasher()
_bearer = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(stored_hash: Optional[str], password: str) -> bool:
    if not stored_hash:
        return False
    try:
        return _hasher.verify(stored_hash, password)
    except (Argon2Error, InvalidHashError):
        return False


def create_token(email: str, role: str) -> str:
    payload = {"sub": email, "role": role, "exp": datetime.now(timezone.utc) + TOKEN_LIFETIME}
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer)) -> dict:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = jwt.decode(
            credentials.credentials,
            JWT_SECRET,
            algorithms=["HS256"],
            options={"require": ["sub", "role", "exp"]},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return {"email": payload["sub"], "role": payload["role"]}


def require_consultant(user: dict = Depends(current_user)) -> dict:
    if user["role"] != "consultant":
        raise HTTPException(status_code=403, detail="Consultant access required")
    return user


def ensure_self_or_consultant(user: dict, email: str) -> None:
    if user["role"] != "consultant" and user["email"] != email:
        raise HTTPException(status_code=403, detail="Access denied")
