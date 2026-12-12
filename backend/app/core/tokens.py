
from datetime import datetime, timedelta, timezone

from jose import jwt

from app.core.config import settings


ALGORITHM = settings.jwt_algorithm


def create_access_token(
    user_id: str,
    organization_id: str | None = None
) -> str:

    expires = datetime.now(timezone.utc) + timedelta(
        minutes=settings.access_token_expire_minutes
    )

    payload = {
        "sub": user_id,
        "exp": expires
    }

    if organization_id:
        payload["organization_id"] = organization_id

    return jwt.encode(
        payload,
        settings.secret_key,
        algorithm=ALGORITHM
    )


def decode_access_token(token: str):
    try:
        return jwt.decode(
            token,
            settings.secret_key,
            algorithms=[ALGORITHM]
        )
    except Exception:
        return None
