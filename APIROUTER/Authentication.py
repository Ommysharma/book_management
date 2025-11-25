from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import timedelta

from IntegrationCore.Database import get_db
from Infrastructure.DatabaseModels import User
from Infrastructure.User import UserCreate, UserRead, Token
from IntegrationCore.Security import get_password_hash, verify_password, create_access_token
from IntegrationCore.AuthDependancy import get_current_user
from IntegrationCore.Config import settings

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def register_user(
        user_in: UserCreate,
        db: Annotated[AsyncSession, Depends(get_db)]
):
    """Register a new user, checking for existing username or email."""
    # Check if username or email already exists
    user_exists = await db.execute(
        select(User).where((User.username == user_in.username) | (User.email == user_in.email))
    )
    if user_exists.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email already registered"
        )

    # Hash password and create user
    hashed_password = get_password_hash(user_in.password)
    db_user = User(
        username=user_in.username,
        email=user_in.email,
        hashed_password=hashed_password,
        role=user_in.role.lower()  # Ensure role is standardized
    )

    db.add(db_user)
    await db.commit()
    await db.refresh(db_user)

    return db_user


@router.post("/login", response_model=Token)
async def login_for_access_token(
        form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
        db: Annotated[AsyncSession, Depends(get_db)]
):
    """Authenticate user and return a JWT access token."""
    # Retrieve user by username
    user_result = await db.execute(select(User).where(User.username == form_data.username))
    user = user_result.scalars().first()
    print(user)

    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Create the access token
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.id, "role": user.role},
        expires_delta=access_token_expires
    )

    return {"access_token": access_token, "token_type": "bearer"}


# @router.get("/me", response_model=UserRead)
# async def read_users_me(
#         current_user: Annotated[User, Depends(get_current_user)]
# ):
#     """Retrieve details of the currently authenticated user."""
#     return current_user