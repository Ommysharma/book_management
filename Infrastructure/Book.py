from pydantic import BaseModel, Field
from typing import Optional, List

from Infrastructure.Review import ReviewRead


# # --- Create Schemas (Request) ---
class BookCreate(BaseModel):
    id :int
    title: str
    author: str
    genre: str
    summary: Optional[str] = None
    year_published: int

# --- Update Schemas (Request) ---
class BookUpdate(BaseModel):
    title: str | None = None
    author: str | None = None
    summary: str | None = None


# --- Read Schemas (Response) ---
class BookRead(BaseModel):
    id: int
    title: str
    author: str
    genre: str
    summary: Optional[str] = None
    year_published: int


# --- Book Details with Reviews ---
class BookReadWithReviews(BookRead):
    reviews: List[ReviewRead] = []


# --- Recommendation Schemas ---
class Recommendation(BaseModel):
    book_id: int
    title: str
    reason: str = Field(..., description="AI-generated reason for the recommendation.")


class RecommendationList(BaseModel):
    recommendations: List[Recommendation]