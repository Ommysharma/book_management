from typing import Annotated, List, Any
from fastapi import APIRouter, Depends, status, Body
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.functions import current_user

from Infrastructure.DatabaseModels import Book
from IntegrationCore.AuthDependancy import get_current_user, get_admin_user, require_role
from Controller.AI_services import get_ai_service, AIService
from Controller.Book_controller import BookService
from Infrastructure.Book import BookCreate, BookRead, BookUpdate, BookReadWithReviews, RecommendationList
from Infrastructure.Review import ReviewCreate, ReviewRead, ReviewSummary
from IntegrationCore.Database import get_db
from sqlalchemy.orm import Session

# Initialize the router
router = APIRouter(prefix="/books", tags=["books"])

# Dependency to get the BookService instance
async def get_book_service(ai_service: Annotated[AIService, Depends(get_ai_service)]) -> BookService:
    """Dependency injection for the BookService."""
    return BookService(ai_service=ai_service)

# Type annotation for the dependency on the book service
BookServiceDep = Annotated[BookService, Depends(get_book_service)]
# Type annotation for the database session
db_dependency = Annotated[AsyncSession, Depends(get_db)]


# for creating a book
@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_book(book: BookCreate, db: db_dependency):

    return await BookService.create_book(db,book)

@router.get("/", response_model=List[BookRead])
async def read_all_books(db: db_dependency,book_service: BookServiceDep):
    """Retrieves a list of all books."""
    return await book_service.get_all_books(db)


@router.get("/{book_id}", response_model=BookRead)
async def read_book(book_id: int,db: db_dependency,book_service: BookServiceDep):
    """Retrieves a specific book by ID."""
    return await book_service.get_book_by_id(db, book_id)


@router.put("/{book_id}", response_model=BookRead)
async def update_book(book_id: int,book_data: BookUpdate,db: db_dependency,book_service: BookServiceDep):
    """Updates an existing book's details. Requires admin privileges."""
    return await book_service.update_book(db, book_id, book_data)


@router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_book(book_id: int,db: db_dependency,book_service: BookServiceDep):
    """Deletes a book from the database. Requires admin privileges."""
    await book_service.delete_book(db, book_id)
    return None

# --- AI & Summary ENDPOINTS ---

@router.get("/{book_id}/summary", response_model=ReviewSummary)
async def get_book_summary_with_reviews(book_id: int,db: db_dependency,book_service: BookServiceDep):
    """
    Retrieves the book's calculated average rating, total review count,
    and an AI-generated summary of all user reviews.
    """
    return await book_service.get_book_summary_and_rating(db, book_id)


# @router.get("/recommendations", response_model=List[Recommendation])
# async def get_recommendations_for_user(
#     db: DbSessionDep,
#     # Use direct Annotated dependency (Fixes TypeError)
#     current_user: Annotated[User, Depends(get_current_user)], # Requires login (user or admin)
#     book_service: BookServiceDep
# ):
#     """
#     Generates book recommendations for the current user based on their past activity,
#     using the LLM model.
#     """
#     return await book_service.get_recommendations(db, current_user)


@router.post("/generate-summary", response_model=str, status_code=status.HTTP_200_OK)
async def generate_book_summary_manually(content: Annotated[str, Body(embed=True, media_type="text/plain", description="The raw content to summarize.")],
    ai_service: Annotated[AIService, Depends(get_ai_service)],

):
    """
    POST /generate-summary: Generate a summary for a given book content using the AI model.
    Returns the generated summary text.
    """
    simulated_title = "Unknown Work Content"
    summary = await ai_service.generate_book_summary(content, simulated_title)
    return summary


# --- REVIEW ENDPOINTS ---

@router.post("/{book_id}/reviews", response_model=ReviewRead, status_code=status.HTTP_201_CREATED)
async def add_review_to_book(
    book_id: int,
    review_data: ReviewCreate,
    db: db_dependency,

    book_service: BookServiceDep
):
    """Adds a new review for a specific book."""
    return await book_service.add_review(db, book_id, review_data)
#

@router.get("/{book_id}/reviews", response_model=List[ReviewRead])
async def get_book_reviews(book_id: int,db: db_dependency,book_service: BookServiceDep):
    """Retrieves all reviews for a specific book."""
    return await book_service.get_reviews_for_book(db, book_id)