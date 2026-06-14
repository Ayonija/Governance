"""
Dev-only seed: create a tenant + user so you can sign in via the login flow.

    python -m scripts.seed_dev_user

Then log in at http://localhost:3000/login with:

    email:    dev@local.test
    password: dev-password-change-me

The frontend exchanges those for an access token via POST /api/v1/auth/login and
stores it in localStorage. This script also prints a long-lived (7-day) JWT you
can paste directly for scripting / curl against the API:

    localStorage.setItem('gov_token', '<token>'); location.reload();

NOT for production — the printed token bypasses the normal login flow.
"""
import asyncio
import time
import uuid

import bcrypt
from jose import jwt
from sqlalchemy import select

from app.config import get_settings
from app.infrastructure.database.models import TenantModel, UserModel
from app.infrastructure.database.session import AsyncSessionFactory, engine

SETTINGS = get_settings()
TENANT_SLUG = "dev"
USER_EMAIL = "dev@local.test"
USER_ROLE = "owner"
TOKEN_TTL_DAYS = 7


def _hash_password(plaintext: str) -> str:
    return bcrypt.hashpw(plaintext.encode()[:72], bcrypt.gensalt()).decode()


async def seed() -> str:
    async with AsyncSessionFactory() as session:
        tenant = (
            await session.execute(select(TenantModel).where(TenantModel.slug == TENANT_SLUG))
        ).scalar_one_or_none()
        if tenant is None:
            tenant = TenantModel(
                id=uuid.uuid4(), name="Dev Workspace", slug=TENANT_SLUG, plan="enterprise"
            )
            session.add(tenant)
            await session.flush()

        user = (
            await session.execute(
                select(UserModel).where(
                    UserModel.tenant_id == tenant.id, UserModel.email == USER_EMAIL
                )
            )
        ).scalar_one_or_none()
        if user is None:
            user = UserModel(
                id=uuid.uuid4(),
                tenant_id=tenant.id,
                email=USER_EMAIL,
                hashed_password=_hash_password("dev-password-change-me"),
                role=USER_ROLE,
            )
            session.add(user)

        await session.commit()

        payload = {
            "sub": str(user.id),
            "tenant_id": str(tenant.id),
            "email": user.email,
            "role": user.role,
            "iat": int(time.time()),
            "exp": int(time.time()) + TOKEN_TTL_DAYS * 24 * 3600,
            "type": "access",
        }
        return jwt.encode(payload, SETTINGS.jwt_secret_key, algorithm=SETTINGS.jwt_algorithm)


async def main() -> None:
    token = await seed()
    await engine.dispose()
    print("\n  Tenant:", TENANT_SLUG, "  User:", USER_EMAIL, f"({USER_ROLE})")
    print("\n  JWT (valid 7 days):\n")
    print(token)
    print("\n  In the browser console at http://localhost:3000, run:\n")
    print(f"    localStorage.setItem('gov_token', '{token}'); location.reload();\n")


if __name__ == "__main__":
    asyncio.run(main())
