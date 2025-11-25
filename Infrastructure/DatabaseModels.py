import enum
from datetime import datetime
from typing import List, Optional

from sqlalchemy import Column,Integer, String, Text, DateTime, ForeignKey, Float, Enum, Boolean
from sqlalchemy.orm import relationship, Mapped, mapped_column
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class Role(enum.Enum):
    """Defines the roles a user can have."""
    user = "user"
    admin = "admin"

# --- Models ---

# class User(Base):
#     """Represents a registered user in the system."""
#     __tablename__ = "users"
#
#     # Core fields
#     id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
#     username: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
#     email: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
#     hashed_password: Mapped[str] = mapped_column(String, nullable=False)
#
#     # Role management
#     role: Mapped[Role] = mapped_column(Enum(Role), default=Role.user, nullable=False)
#     is_active: Mapped[bool] = mapped_column(Boolean, default=True)
#
#     # Timestamps
#     created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
#
#     # Relationships
#     reviews: Mapped[List["Review"]] = relationship("Review", back_populates="user")
#
#     def __repr__(self) -> str:
#         return f"User(id={self.id}, username='{self.username}', role='{self.role.value}')"

# class Book(Base):
#     """Represents a book in the library/database."""
#     __tablename__ = "books"
#
#     id = Column(Integer, primary_key=True, nullable=False, index=True)
#     title = Column(String, index=True, nullable=False)
#     author = Column(String, index=True, nullable=False)
#     genre = Column(String, nullable=False)
#     summary = Column(Text)
#     year_published = Column(Integer, nullable=False)
#
#     reviews = relationship("Review", back_populates="book")
#
#     def __repr__(self):
#         return f"Book(id={self.id}, title='{self.title}', author='{self.author}', genre='{self.genre}')"


#
# class Review(Base):
#     """Represents a user's review and rating for a specific book."""
#     __tablename__ = "reviews"
#
#     # Core fields
#     id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
#     rating: Mapped[float] = mapped_column(Float, nullable=False)
#     review_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
#
#     # Foreign Keys
#     user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
#     book_id: Mapped[int] = mapped_column(ForeignKey("books.id"), nullable=False)
#
#     # Relationships
#     user: Mapped["User"] = relationship("User", back_populates="reviews")
#     book: Mapped["Book"] = relationship("Book", back_populates="reviews")
#
#     def __repr__(self) -> str:
#         return f"Review(id={self.id}, rating={self.rating}, user_id={self.user_id}, book_id={self.book_id})"# app/db/models.py




class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(150), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String(50), default="user")   # roles: user/admin

    # Relationship to reviews (not required but good for linking)
    reviews = relationship("Review", back_populates="user", cascade="all, delete-orphan")


class Book(Base):
    __tablename__ = "books"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    author = Column(String(255), nullable=False)
    genre = Column(String(100), nullable=True)
    year_published = Column(Integer, nullable=True)
    summary = Column(Text, nullable=True)

    # Relationship to reviews
    reviews = relationship("Review", back_populates="book", cascade="all, delete-orphan")


class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)
    book_id = Column(Integer, ForeignKey("books.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    review_text = Column(Text, nullable=True)
    rating = Column(Float, nullable=False)

    # Relationships
    book = relationship("Book", back_populates="reviews")
    user = relationship("User", back_populates="reviews")




