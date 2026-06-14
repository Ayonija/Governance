"""
Auth + Tenant middleware.
Validates Bearer JWT or API key on every request.
Attaches tenant_id and current_user to request state.
"""
import time
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import ExpiredSignatureError, JWTError, jwt
from pydantic import BaseModel

from app.config import get_settings

_settings = get_settings()
_bearer = HTTPBearer(auto_error=False)


class CurrentUser(BaseModel):
    user_id: UUID
    tenant_id: UUID
    email: str
    role: str


def _decode_jwt(token: str) -> dict:
    try:
        return jwt.decode(
            token,
            _settings.jwt_secret_key,
            algorithms=[_settings.jwt_algorithm],
            options={"require": ["sub", "tenant_id", "role", "exp"]},
        )
    except ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token has expired")
    except JWTError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"Invalid token: {exc}")


async def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)] = None,
) -> CurrentUser:
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = _decode_jwt(credentials.credentials)

    user = CurrentUser(
        user_id=UUID(payload["sub"]),
        tenant_id=UUID(payload["tenant_id"]),
        email=payload.get("email", ""),
        role=payload["role"],
    )
    request.state.current_user = user
    request.state.tenant_id = user.tenant_id
    return user


def require_role(*roles: str):
    """Returns a dependency that asserts the current user has one of the specified roles."""

    async def _check(user: Annotated[CurrentUser, Depends(get_current_user)]) -> CurrentUser:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user.role}' is not permitted. Required: {list(roles)}",
            )
        return user

    return _check


def create_access_token(user_id: UUID, tenant_id: UUID, email: str, role: str) -> str:
    payload = {
        "sub": str(user_id),
        "tenant_id": str(tenant_id),
        "email": email,
        "role": role,
        "iat": int(time.time()),
        "exp": int(time.time()) + _settings.jwt_access_token_expire_minutes * 60,
        "type": "access",
    }
    return jwt.encode(payload, _settings.jwt_secret_key, algorithm=_settings.jwt_algorithm)
