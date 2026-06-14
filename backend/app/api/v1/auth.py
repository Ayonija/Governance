"""
Authentication endpoints — password login + current-user lookup.

Issues a short-lived access JWT (see `jwt_access_token_expire_minutes`) that the
frontend stores and sends as `Authorization: Bearer <token>` on every request.
Replaces the dev-only seed-token flow for obtaining credentials.
"""
from typing import Annotated
from uuid import UUID

import bcrypt
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.middleware import CurrentUser, create_access_token, get_current_user
from app.config import get_settings
from app.infrastructure.database.models import TenantModel, UserModel
from app.infrastructure.database.session import get_db_session

router = APIRouter(prefix="/auth", tags=["auth"])

_settings = get_settings()


# ---------------------------------------------------------------------------
# Request / response schemas
# ---------------------------------------------------------------------------

class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3)
    password: str = Field(..., min_length=1)
    # Optional workspace selector — only needed when the same email exists in
    # more than one tenant. Most logins can omit it.
    tenant_slug: str | None = None


class UserResponse(BaseModel):
    id: UUID
    email: str
    role: str
    tenant_id: UUID


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds
    user: UserResponse


# ---------------------------------------------------------------------------
# Password verification
# ---------------------------------------------------------------------------

def _verify_password(plaintext: str, hashed: str) -> bool:
    # bcrypt silently truncates at 72 bytes; mirror the seed/registration hashing.
    try:
        return bcrypt.checkpw(plaintext.encode()[:72], hashed.encode())
    except ValueError:
        # Malformed hash in the DB — treat as a failed match, never a 500.
        return False


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/login", response_model=LoginResponse)
async def login(
    body: LoginRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> LoginResponse:
    # Resolve the candidate user(s). Email is unique per-tenant, so without a
    # tenant_slug an email *could* match more than one workspace.
    stmt = select(UserModel).where(UserModel.email == body.email)
    if body.tenant_slug is not None:
        stmt = stmt.join(TenantModel, UserModel.tenant_id == TenantModel.id).where(
            TenantModel.slug == body.tenant_slug
        )

    users = (await session.execute(stmt)).scalars().all()

    if len(users) > 1:
        # Ambiguous across tenants — caller must disambiguate.
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email exists in multiple workspaces; provide tenant_slug.",
        )

    user = users[0] if users else None

    # Constant-ish response: same 401 whether the user is missing or the
    # password is wrong, to avoid account enumeration.
    if user is None or not _verify_password(body.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been disabled.",
        )

    token = create_access_token(
        user_id=user.id, tenant_id=user.tenant_id, email=user.email, role=user.role
    )

    return LoginResponse(
        access_token=token,
        expires_in=_settings.jwt_access_token_expire_minutes * 60,
        user=UserResponse(
            id=user.id, email=user.email, role=user.role, tenant_id=user.tenant_id
        ),
    )


@router.get("/me", response_model=UserResponse)
async def me(user: Annotated[CurrentUser, Depends(get_current_user)]) -> UserResponse:
    """Return the authenticated user — used by the frontend to validate a stored token."""
    return UserResponse(
        id=user.user_id, email=user.email, role=user.role, tenant_id=user.tenant_id
    )
