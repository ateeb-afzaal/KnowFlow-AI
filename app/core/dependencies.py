from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.database import get_db
from app.modules.users.models import User

bearer_scheme = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.JWT_SECRET_KEY,
            algorithms=["HS256"],
            options={"require_exp": True},
        )

        subject = payload["sub"]
        if isinstance(subject, bool):
            raise ValueError()

        user_id = int(subject)

        if user_id <= 0:
            raise ValueError()

    except (JWTError, ValueError, KeyError, TypeError) as exc:
        raise error from exc

    user = db.get(User, user_id)

    if user is None:
        raise error

    return user