from fastapi import APIRouter, Depends, HTTPException, status
from typing import Dict, Any

from Controller.AI_services import AIService, AIModelProvider, get_ai_service
from Infrastructure.PydanticModels import SummaryRequest, SummaryResponse
from IntegrationCore.AuthDependancy import get_current_user

router = APIRouter(prefix="/ai", tags=["ai"])


@router.post("/generate-summary", response_model=SummaryResponse)
async def generate_summary(
        request: SummaryRequest,
        ai_service: AIService = Depends(get_ai_service),
        current_user: dict = Depends(get_current_user)
):
    """
    Generate summary for book content or reviews
    """
    try:
        if request.type == "book":
            # For book summary, we expect content to be in format: "title|author|genre|year"
            parts = request.content.split("|")
            if len(parts) >= 4:
                title, author, genre, year = parts[0], parts[1], parts[2], int(parts[3])
                summary = await ai_service.generate_book_summary(title, author, genre, year)
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid content format for book summary. Use: title|author|genre|year"
                )
        elif request.type == "review":
            # For review summary, we'd need to pass review data
            # This is a simplified version - in practice, you'd fetch reviews from DB
            summary = await ai_service.generate_review_summary([])
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid type. Use 'book' or 'review'"
            )

        if not summary:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI service is currently unavailable"
            )

        return SummaryResponse(
            summary=summary,
            model_used=str(ai_service.provider.value)
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating summary: {str(e)}"
        )


@router.get("/models")
async def get_available_models(
        ai_service: AIService = Depends(get_ai_service),
        current_user: dict = Depends(get_current_user)
):
    """
    Get available AI models for the current provider
    """
    try:
        models = await ai_service.get_available_models()
        return {
            "provider": ai_service.provider.value,
            "available_models": models
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching models: {str(e)}"
        )


@router.get("/health")
async def ai_health_check(ai_service: AIService = Depends(get_ai_service)):
    """
    Check AI service health
    """
    is_healthy = await ai_service.health_check()
    return {
        "service": "ai",
        "status": "healthy" if is_healthy else "unhealthy",
        "provider": ai_service.provider.value
    }


@router.post("/switch-provider")
async def switch_ai_provider(
        provider: AIModelProvider,
        ai_service: AIService = Depends(get_ai_service),
        current_user: dict = Depends(get_current_user)
):
    """
    Switch AI provider (admin functionality)
    """
    # In a real application, you might want to add admin checks here
    return {
        "message": f"Switched to {provider.value}",
        "previous_provider": ai_service.provider.value,
        "new_provider": provider.value
    }