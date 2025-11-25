from pydantic import BaseModel, Field
from datetime import datetime


# --- Base Schemas ---
class ReviewBase(BaseModel):
    review_text: str = Field(..., min_length=10, max_length=1000)
    rating: int = Field(..., ge=1, le=5)


class ReviewCreate(ReviewBase):
    pass


# --- Read Schemas (Response) ---
class ReviewRead(ReviewBase):
    id: int
    book_id: int
    user_id: int
    created_at: datetime

    class Config:
        from_attributes = True


# --- Aggregation Schema ---
class ReviewSummary(BaseModel):
    average_rating: float
    summary: list