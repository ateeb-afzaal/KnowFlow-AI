from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.core.email import send_welcome_email
from app.core.security import create_access_token, verify_password
from app.db.database import get_db
from app.modules.users.crud import (
    create_user,
    get_user_by_email,
    get_user_by_username,
)
from app.modules.users.models import User
from app.modules.users.schemas import (
    TokenResponse,
    UserCreate,
    UserLogin,
    UserResponse,
)

router = APIRouter(prefix="/users", tags=["Users"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    user_data: UserCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    if get_user_by_username(db, user_data.username):
        raise HTTPException(409, "Username already registered")

    if get_user_by_email(db, user_data.email):
        raise HTTPException(409, "Email already registered")

    try:
        new_user = create_user(db, user_data)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Username or email already registered") from exc

    background_tasks.add_task(
        send_welcome_email,
        new_user.email,
        new_user.name,
    )

    return new_user


@router.post("/login", response_model=TokenResponse)
def login_user(
    credentials: UserLogin,
    db: Session = Depends(get_db),
):
    user = get_user_by_username(db, credentials.username)

    if user is None or not verify_password(
        credentials.password,
        user.hashed_password,
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password",
        )

    token = create_access_token(user.id)

    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserResponse)
def get_my_profile(
    current_user: User = Depends(get_current_user),
):
    return current_user