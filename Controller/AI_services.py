import aiohttp
import json
import logging
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
from enum import Enum
import os

from IntegrationCore.Config import settings

logger = logging.getLogger(__name__)


class AIModelProvider(Enum):

    HUGGINGFACE = "huggingface"



class BaseAIService(ABC):
    """Abstract base class for AI services"""

    @abstractmethod
    async def generate_text(self, prompt: str, **kwargs) -> Optional[str]:
        pass

    @abstractmethod
    async def get_models(self) -> list:
        pass

class HuggingFaceService(BaseAIService):
    """Service for Hugging Face Inference API"""

    def __init__(self, api_key: str = None, model: str = "microsoft/DialoGPT-large"):
        self.api_key = api_key or os.getenv("HUGGINGFACE_API_KEY")
        self.model = model
        self.session = None

    async def ensure_session(self):
        if self.session is None:
            self.session = aiohttp.ClientSession(
                headers={"Authorization": f"Bearer {self.api_key}"}
            )

    async def generate_text(self, prompt: str, **kwargs) -> Optional[str]:
        """Generate text using Hugging Face API"""
        await self.ensure_session()

        try:
            payload = {
                "inputs": prompt,
                "parameters": {
                    "max_new_tokens": kwargs.get("max_tokens", 500),
                    "temperature": kwargs.get("temperature", 0.7),
                    "do_sample": True
                }
            }

            async with self.session.post(
                    f"https://api-inference.huggingface.co/models/{self.model}",
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=120)
            ) as response:
                if response.status == 200:
                    result = await response.json()
                    # Handle different response formats from HF
                    if isinstance(result, list) and len(result) > 0:
                        return result[0].get("generated_text", "").strip()
                    elif isinstance(result, dict):
                        return result.get("generated_text", "").strip()
                    return str(result)
                else:
                    error_text = await response.text()
                    logger.error(f"HuggingFace API error: {response.status} - {error_text}")
                    return None

        except aiohttp.ClientError as e:
            logger.error(f"Network error calling HuggingFace: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error with HuggingFace: {str(e)}")
            return None

    async def get_models(self) -> list:
        """Get available Hugging Face models"""
        return [
            "microsoft/DialoGPT-large",
            "microsoft/DialoGPT-medium",
            "facebook/blenderbot-400M-distill",
            "google/flan-t5-large"
        ]



class AIService:
    """Main AI service that can work with multiple providers"""

    def __init__(self, provider: AIModelProvider = None, **kwargs):
        self.provider = provider or AIModelProvider(settings.HUGGINGFACE)
        self.service = self._initialize_service(**kwargs)

    def _initialize_service(self, **kwargs) -> BaseAIService:
        """Initialize the appropriate AI service based on provider"""

        if self.provider == AIModelProvider.HUGGINGFACE:
            return HuggingFaceService(
                api_key=kwargs.get("api_key"),
                model=kwargs.get("model_name", "microsoft/DialoGPT-large")
            )
        else:
            pass


    async def generate_book_summary(self, title: str, author: str, genre: str, year: int) -> Optional[str]:
        """Generate book summary using AI model"""
        prompt = self._create_book_summary_prompt(title, author, genre, year)
        return await self.service.generate_text(prompt)

    async def generate_review_summary(self, reviews: list) -> Optional[str]:
        """Generate summary of multiple reviews"""
        if not reviews:
            return "No reviews available for this book yet."

        prompt = self._create_review_summary_prompt(reviews)
        return await self.service.generate_text(prompt)

    async def generate_recommendations(self, user_preferences: dict, available_books: list) -> Optional[str]:
        """Generate personalized book recommendations"""
        prompt = self._create_recommendation_prompt(user_preferences, available_books)
        return await self.service.generate_text(prompt)

    def _create_book_summary_prompt(self, title: str, author: str, genre: str, year: int) -> str:
        return f"""
        Generate a concise and engaging summary for a book with the following details:

        Title: {title}
        Author: {author}
        Genre: {genre}
        Year Published: {year}

        Please create a 2-3 paragraph summary that:
        1. Captures the essence and potential themes of the book
        2. Is written in an engaging style that would make readers curious
        3. Fits the genre and time period appropriately
        4. Highlights what makes this book potentially interesting

        Since I don't have the actual content, create an imaginative yet plausible summary
        that reflects what this book might be about based on its metadata.
        """

    def _create_review_summary_prompt(self, reviews: list) -> str:
        review_texts = [f"Rating: {review.rating}/5 - Review: {review.review_text}" for review in reviews[:10]]
        reviews_combined = "\n".join(review_texts)

        return f"""
        Analyze the following book reviews and provide a concise summary of the overall sentiment:

        {reviews_combined}

        Please provide a 1-2 paragraph summary that captures:
        - The general consensus and overall rating trend
        - Main praises and positive aspects mentioned by readers
        - Common criticisms or areas for improvement
        - Key themes in reader feedback
        - Overall reader satisfaction level

        Be objective, balanced, and focus on the most frequently mentioned points.
        """

    def _create_recommendation_prompt(self, user_preferences: dict, available_books: list) -> str:
        books_info = "\n".join([f"- {book.title} by {book.author} ({book.genre}, {book.year_published})"
                                for book in available_books[:20]])

        return f"""
        Based on the following user preferences and available books, provide personalized book recommendations:

        User Preferences:
        - Favorite Genres: {user_preferences.get('favorite_genres', ['Any'])}
        - Favorite Authors: {user_preferences.get('favorite_authors', ['Any'])}
        - Previously Liked Books: {user_preferences.get('liked_books', [])}
        - Reading Interests: {user_preferences.get('interests', ['General'])}

        Available Books:
        {books_info}

        Please recommend 3-5 books that would suit this reader's tastes. For each recommendation, provide:
        1. Why it matches their preferences
        2. Key aspects they might enjoy
        3. Any content notes if relevant

        Focus on diverse recommendations that cover different aspects of their preferences.
        """

    async def get_available_models(self) -> list:
        """Get available models for the current provider"""
        return await self.service.get_models()

    async def health_check(self) -> bool:
        """Check if the AI service is healthy"""
        try:
            # Try a simple prompt to check service health
            test_prompt = "Respond with 'OK' if you're working."
            response = await self.service.generate_text(test_prompt, max_tokens=10)
            return response is not None and "OK" in response.upper()
        except Exception:
            return False

    async def close(self):
        """Clean up resources"""
        if hasattr(self.service, 'session') and self.service.session:
            await self.service.session.close()


# Factory function for dependency injection
def get_ai_service() -> AIService:
    return AIService()


# Context manager for AI service
class AIServiceContext:
    def __init__(self, provider: AIModelProvider = None, **kwargs):
        self.ai_service = AIService(provider, **kwargs)

    async def __aenter__(self):
        return self.ai_service

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.ai_service.close()