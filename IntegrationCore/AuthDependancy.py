from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from IntegrationCore.Config import settings
from IntegrationCore.Database import get_db
from Infrastructure.DatabaseModels import User, Role # Ensure User and Role are imported

# OAuth2 scheme: expects a Bearer token in the Authorization header
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

# --- Error Handling Details ---
CREDENTIALS_EXCEPTION = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Could not validate credentials",
    headers={"WWW-Authenticate": "Bearer"},
)


# --- Core Authentication Function ---
async def get_current_user(
        db: Annotated[AsyncSession, Depends(get_db())],
        token: Annotated[str, Depends(oauth2_scheme)]
) -> User:
    """Decodes the JWT token and fetches the User object from the database."""
    try:
        # 1. Decode the token payload
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id: int = payload.get("sub")
        if user_id is None:
            raise CREDENTIALS_EXCEPTION

    except JWTError:
        raise CREDENTIALS_EXCEPTION

    # 2. Retrieve user from database
    user_result = await db.execute(select(User).where(User.id == user_id))
    user = user_result.scalars().first()

    if user is None:
        raise CREDENTIALS_EXCEPTION

    return user


# --- Role-Based Access Control Dependencies ---

def require_role(required_role: str):
    """
    Factory function that creates a dependency to enforce specific user roles.
    e.g., Depends(require_role("admin"))
    """

    async def role_checker(current_user: Annotated[User, Depends(get_current_user)]):
        if current_user.role != required_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"User does not have the required role: {required_role}"
            )
        return current_user

    return role_checker


# Predefined dependencies
get_admin_user = require_role("admin")
get_general_user = require_role("user")