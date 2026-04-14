"""Review & Collaboration API routes."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.routes.auth import get_current_user, require_role
from app.services.auth_service import UserRole
from app.services.review_service import (
    ReviewService,
    CreateReviewRequest,
    ReviewActionRequest,
    ReviewOut,
    NotificationOut,
)

router = APIRouter(prefix="/reviews", tags=["Reviews"])
review_service = ReviewService()


@router.post("/assign", response_model=ReviewOut, status_code=status.HTTP_201_CREATED)
def assign_reviewer(
    req: CreateReviewRequest,
    user: dict = Depends(require_role(UserRole.ADMIN, UserRole.MEDICAL_WRITER)),
):
    """Assign a reviewer to a study section (admin / medical_writer only)."""
    try:
        return review_service.assign_reviewer(req, assigned_by_email=user["email"])
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/study/{study_id}", response_model=list[ReviewOut])
def get_study_reviews(study_id: str, user: dict = Depends(get_current_user)):
    """Get all reviews for a study."""
    return review_service.get_reviews_for_study(study_id)


@router.get("/notifications", response_model=list[NotificationOut])
def get_notifications(user: dict = Depends(get_current_user)):
    """Get pending review notifications for the current user."""
    return review_service.get_notifications_for_user(user["email"])


@router.get("/notifications/count")
def get_notification_count(user: dict = Depends(get_current_user)):
    """Get count of pending reviews for the current user."""
    return {"count": review_service.get_notification_count(user["email"])}


@router.get("/my-reviews", response_model=list[ReviewOut])
def get_my_reviews(user: dict = Depends(get_current_user)):
    """Get all reviews assigned to the current user."""
    return review_service.get_all_reviews_for_user(user["email"])


@router.post("/{review_id}/approve", response_model=ReviewOut)
def approve_review(review_id: str, req: ReviewActionRequest = None, user: dict = Depends(get_current_user)):
    """Approve a review."""
    comment = req.comment if req else None
    try:
        return review_service.approve_review(review_id, user["email"], comment)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))


@router.post("/{review_id}/reject", response_model=ReviewOut)
def reject_review(review_id: str, req: ReviewActionRequest = None, user: dict = Depends(get_current_user)):
    """Reject a review."""
    comment = req.comment if req else None
    try:
        return review_service.reject_review(review_id, user["email"], comment)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
