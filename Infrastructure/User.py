from pydantic import BaseModel, EmailStr


# --- Base Schemas ---
class UserBase(BaseModel):
    username: str
    email: EmailStr


class UserCreate(UserBase):

    password: str
    role: str = "user"  # Default role is 'user'


# --- Read Schemas (Response) ---
class UserRead(UserBase):
    id: int
    role: str

    class Config:
        from_attributes = True


# --- Authentication Schemas ---
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    user_id: int | None = None
    role: str | None = None