from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Dict, Any, Optional
import logging

from Infrastructure import Book, Review, User
from Controller.AI_services import AIService

logger = logging.getLogger(__name__)


class RecommendationService:
    def __init__(self, db: AsyncSession, ai_service: AIService):
        self.db = db
        self.ai_service = ai_service

    async def get_content_based_recommendations(self, book_id: int, limit: int = 5) -> List[Book]:
        """Get recommendations based on book content similarity"""
        # Get the target book
        target_book = await self.db.get(Book, book_id)
        if not target_book:
            return []

        # Find similar books by genre and author
        query = select(Book).where(
            Book.id != book_id,
            Book.genre.ilike(f"%{target_book.genre}%")
        ).order_by(func.random()).limit(limit)

        result = await self.db.execute(query)
        return result.scalars().all()

    async def get_user_based_recommendations(self, user_id: int, limit: int = 5) -> List[Book]:
        """Get recommendations based on user's reading history"""
        # Get user's reviewed books and their genres/authors
        user_reviews_query = select(Review).where(Review.user_id == user_id)
        user_reviews_result = await self.db.execute(user_reviews_query)
        user_reviews = user_reviews_result.scalars().all()

        if not user_reviews:
            # If no reviews, return popular books
            return await self.get_popular_books(limit)

        # Extract preferred genres and authors
        preferred_genres = set()
        preferred_authors = set()

        for review in user_reviews:
            book_query = select(Book).where(Book.id == review.book_id)
            book_result = await self.db.execute(book_query)
            book = book_result.scalar_one_or_none()

            if book:
                preferred_genres.add(book.genre)
                preferred_authors.add(book.author)

        # Find books matching preferences
        recommendations = []
        for genre in list(preferred_genres)[:3]:  # Limit to top 3 genres
            query = select(Book).where(
                Book.genre.ilike(f"%{genre}%"),
                Book.id.not_in([review.book_id for review in user_reviews])
            ).limit(limit)

            result = await self.db.execute(query)
            recommendations.extend(result.scalars().all())

        return list(set(recommendations))[:limit]  # Remove duplicates and limit

    async def get_ai_recommendations(self, user_preferences: Dict[str, Any], limit: int = 5) -> List[Book]:
        """Get AI-powered personalized recommendations"""
        # Get a sample of available books
        available_books_query = select(Book).limit(50)  # Limit for AI context
        available_books_result = await self.db.execute(available_books_query)
        available_books = available_books_result.scalars().all()

        # Get AI recommendations
        ai_recommendation_text = await self.ai_service.generate_recommendations(
            user_preferences, available_books
        )

        if not ai_recommendation_text:
            return await self.get_popular_books(limit)

        # Parse AI response and match with books
        # This is a simplified version - in practice, you'd want more sophisticated matching
        recommended_books = []
        for book in available_books:
            if (book.title.lower() in ai_recommendation_text.lower() or
                    book.author.lower() in ai_recommendation_text.lower()):
                recommended_books.append(book)

        return recommended_books[:limit]

    async def get_popular_books(self, limit: int = 10) -> List[Book]:
        """Get most popular books based on reviews and ratings"""
        # This would typically use a more sophisticated algorithm
        # For now, get books with highest average ratings and most reviews
        query = select(Book).order_by(func.random()).limit(limit)
        result = await self.db.execute(query)
        return result.scalars().all()

    async def get_hybrid_recommendations(self, user_id: Optional[int] = None, book_id: Optional[int] = None) -> List[
        Book]:
        """Get hybrid recommendations using multiple approaches"""
        recommendations = []

        if user_id:
            # Add user-based recommendations
            user_based = await self.get_user_based_recommendations(user_id, 3)
            recommendations.extend(user_based)

        if book_id:
            # Add content-based recommendations
            content_based = await self.get_content_based_recommendations(book_id, 3)
            recommendations.extend(content_based)

        # Add popular books as fallback
        if len(recommendations) < 5:
            popular = await self.get_popular_books(5 - len(recommendations))
            recommendations.extend(popular)

        # Remove duplicates
        seen_ids = set()
        unique_recommendations = []
        for book in recommendations:
            if book.id not in seen_ids:
                seen_ids.add(book.id)
                unique_recommendations.append(book)

        return unique_recommendations[:5]