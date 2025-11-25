from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_,text
from sqlalchemy.orm import selectinload
from typing import List, Optional, Dict, Any, Coroutine, Sequence
import logging

from Infrastructure.DatabaseModels import Book, Review, User
from Infrastructure.Book import BookCreate, BookUpdate, Recommendation
from Infrastructure.Review import ReviewCreate, ReviewSummary
from Controller.AI_services import AIService
from fastapi import HTTPException, status

logger = logging.getLogger(__name__)


class BookService:
    """Handles all business logic and database operations for Books and Reviews."""

    def __init__(self, ai_service: AIService):
        self.ai_service = ai_service

    @staticmethod
    async def create_book(db: AsyncSession, book_data: BookCreate) -> dict[str, str | Book]:
        """
        Creates a new book record. Ensures the returned object is the ORM model,
        not the session.
        """
        book_dict = book_data.model_dump(exclude_unset=True)
        print(book_dict)
        new_book = Book(**book_dict)
        print(new_book)

        db.add(new_book)
        await db.commit()
        await db.refresh(new_book)

        return {"message": "Book created successfully", "data": new_book}

    

    async def get_all_books(self, db: AsyncSession) -> Sequence[Book]:
        """Retrieves all books."""
        result = await db.execute(select(Book))
        return result.scalars().all()

    async def get_book_by_id(self, db: AsyncSession, book_id: int) -> type[Book]:
        """Retrieves a specific book by ID."""
        book = await db.get(Book, book_id)
        print(book)
        if not book:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Book not found")
        return book

    async def add_review(self, db: AsyncSession, book_id: int, user_id: int, review_data: ReviewCreate) -> Review:
        """Adds a new review for a book."""
        await self.get_book_by_id(db, book_id)  # ensure book exists

        # Check for existing review by the same user
        existing_review_q = select(Review).where(
            Review.book_id == book_id,
            Review.user_id == user_id
        )
        existing_review = (await db.execute(existing_review_q)).scalar_one_or_none()

        if existing_review:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User has already submitted a review for this book."
            )

        new_review = Review(
            book_id=book_id,
            user_id=user_id,
            rating=review_data.rating,
            comment=review_data.comment
        )

        db.add(new_review)
        await db.commit()
        await db.refresh(new_review)
        return new_review

    async def get_reviews_for_book(self, db: AsyncSession, book_id: int) -> List[Review]:
        """Retrieves all reviews for a specific book."""
        q = select(Review).where(Review.book_id == book_id).order_by(Review.created_at.desc())
        result = await db.execute(q)
        return result.scalars().all()

    async def get_book_summary_and_rating(self, db: AsyncSession, book_id: int) :
        """Return average rating, review count, and AI-generated review summary."""

        # ---------------------------------------------------------
        # 1) Get rating statistics using raw SQL
        # ---------------------------------------------------------
        stats_sql = text("""SELECT AVG(rating) AS avg_rating,COUNT(id) AS review_count FROM reviews WHERE book_id = :book_id""")

        stats_result = (await db.execute(stats_sql, {"book_id": book_id})).mappings().first()

        avg_rating = float(stats_result["avg_rating"]) if stats_result and stats_result["avg_rating"] is not None else 0.0
        print(avg_rating)
        review_count = int(stats_result["review_count"]) if stats_result else 0

        # ---------------------------------------------------------
        # 2) Fetch up to 20 review comments (raw SQL)
        # ---------------------------------------------------------
        comments_sql = text("""SELECT review_text FROM reviews WHERE book_id = :book_id LIMIT 20""")

        rows = (await db.execute(comments_sql, {"book_id": book_id})).all()
        comments = [row[0] for row in rows if row[0]]

        # ---------------------------------------------------------
        # 3) Fetch book title (raw SQL)
        # ---------------------------------------------------------
        title_sql = text("""SELECT title FROM books WHERE id = :book_id""")
        title_row = (await db.execute(title_sql, {"book_id": book_id})).first()
        book_title = title_row[0] if title_row else "Unknown Book"
        print(book_title)

        return ReviewSummary(average_rating=round(avg_rating, 2), summary=comments)

    async def get_recommendations(self, db: AsyncSession, user: User) -> List[Recommendation]:
        """Generates book recommendations based on user's reviews."""
        # 1. Fetch user's reviews
        user_reviews_q = select(Review).where(Review.user_id == user.id)
        user_reviews = (await db.execute(user_reviews_q)).scalars().all()

        if not user_reviews:
            # Fallback to general recommendations if no user history
            prompt_data = "The user has no review history. Recommend 3 highly-rated popular books."
        else:
            # Create prompt context from reviews
            review_context = [
                f"Book: {review.book.title}, Rating: {review.rating}/5, Comment: {review.comment}"
                for review in user_reviews if review.book
            ]
            prompt_data = "Based on the following user reviews, recommend 3 new books they might like:\n" + "\n".join(
                review_context)

        try:
            # 2. Call the AI service to generate structured JSON recommendations
            recommendations_json = await self.ai_service.generate_recommendations(prompt_data)

            # Assuming the AI service returns a list of dictionaries matching the Recommendation schema
            # If the AI service returns a string, you might need to parse it with json.loads()
            recommendations = [Recommendation(**rec) for rec in recommendations_json]
            return recommendations

        except Exception as e:
            print(f"Error generating recommendations: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to generate recommendations. Please try again later."
            )

    async def update_book(self, db, book_id, book_data):
        pass

    async def delete_book(self, db, book_id):
        pass

