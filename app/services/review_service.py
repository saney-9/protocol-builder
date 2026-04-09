"""Review & Collaboration service — section-level review assignments in Neo4j."""

from datetime import datetime, timezone
from uuid import uuid4

from loguru import logger
from pydantic import BaseModel, Field

from app.core.database import Neo4jConnection


# ── Models ────────────────────────────────────────────────────────────────────

class ReviewStatus:
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class CreateReviewRequest(BaseModel):
    study_id: str
    section: str  # e.g. "identification", "rationale", "objectives_and_endpoints"
    field: str | None = None  # optional specific field within the section
    reviewer_email: str
    message: str | None = None  # optional message from the writer


class ReviewActionRequest(BaseModel):
    comment: str | None = None


class ReviewOut(BaseModel):
    id: str
    study_id: str
    section: str
    field: str | None = None
    assigned_by: str
    assigned_to: str
    reviewer_name: str = ""
    assigner_name: str = ""
    status: str
    message: str | None = None
    comment: str | None = None
    created_at: str
    updated_at: str
    study_title: str = ""


class NotificationOut(BaseModel):
    id: str
    study_id: str
    study_title: str
    section: str
    field: str | None = None
    assigned_by: str
    assigner_name: str
    message: str | None = None
    status: str
    created_at: str


# ── Service ───────────────────────────────────────────────────────────────────

class ReviewService:

    def assign_reviewer(self, req: CreateReviewRequest, assigned_by_email: str) -> ReviewOut:
        """Create a review assignment for a section/field of a study."""
        review_id = str(uuid4())
        now = datetime.now(timezone.utc).isoformat()

        with Neo4jConnection.get_session() as session:
            # Verify study exists
            study_rec = session.run(
                "MATCH (s:Study {id: $sid}) RETURN s.title AS title",
                sid=req.study_id,
            ).single()
            if study_rec is None:
                raise ValueError(f"Study {req.study_id} not found")

            # Verify reviewer user exists
            reviewer_rec = session.run(
                "MATCH (u:User {email: $email}) RETURN u.full_name AS name",
                email=req.reviewer_email,
            ).single()
            if reviewer_rec is None:
                raise ValueError(f"User {req.reviewer_email} not found")

            # Verify assigner exists
            assigner_rec = session.run(
                "MATCH (u:User {email: $email}) RETURN u.full_name AS name",
                email=assigned_by_email,
            ).single()

            # Check for existing pending review on same section by same reviewer
            existing = session.run(
                """
                MATCH (r:Review {study_id: $sid, section: $section, assigned_to: $to, status: 'pending'})
                RETURN r
                """,
                sid=req.study_id, section=req.section, to=req.reviewer_email,
            ).single()
            if existing:
                raise ValueError("A pending review already exists for this reviewer on this section")

            # Create review node
            session.run(
                """
                CREATE (r:Review {
                    id: $id, study_id: $study_id, section: $section,
                    field: $field, assigned_by: $assigned_by, assigned_to: $assigned_to,
                    status: $status, message: $message, comment: null,
                    created_at: $now, updated_at: $now
                })
                """,
                id=review_id, study_id=req.study_id, section=req.section,
                field=req.field, assigned_by=assigned_by_email,
                assigned_to=req.reviewer_email, status=ReviewStatus.PENDING,
                message=req.message, now=now,
            )

        logger.info(f"Review {review_id} assigned: {req.section} -> {req.reviewer_email}")
        return ReviewOut(
            id=review_id, study_id=req.study_id, section=req.section,
            field=req.field, assigned_by=assigned_by_email,
            assigned_to=req.reviewer_email,
            reviewer_name=reviewer_rec["name"] if reviewer_rec else "",
            assigner_name=assigner_rec["name"] if assigner_rec else "",
            status=ReviewStatus.PENDING, message=req.message,
            created_at=now, updated_at=now,
            study_title=study_rec["title"] or "",
        )

    def get_reviews_for_study(self, study_id: str) -> list[ReviewOut]:
        """List all reviews for a given study."""
        with Neo4jConnection.get_session() as session:
            records = session.run(
                """
                MATCH (r:Review {study_id: $sid})
                OPTIONAL MATCH (reviewer:User {email: r.assigned_to})
                OPTIONAL MATCH (assigner:User {email: r.assigned_by})
                OPTIONAL MATCH (s:Study {id: r.study_id})
                RETURN r, reviewer.full_name AS reviewer_name,
                       assigner.full_name AS assigner_name,
                       s.title AS study_title
                ORDER BY r.created_at DESC
                """,
                sid=study_id,
            )
            return [self._to_review_out(rec) for rec in records]

    def get_notifications_for_user(self, user_email: str) -> list[NotificationOut]:
        """Get pending review notifications for the current user."""
        with Neo4jConnection.get_session() as session:
            records = session.run(
                """
                MATCH (r:Review {assigned_to: $email, status: 'pending'})
                OPTIONAL MATCH (assigner:User {email: r.assigned_by})
                OPTIONAL MATCH (s:Study {id: r.study_id})
                RETURN r, assigner.full_name AS assigner_name, s.title AS study_title
                ORDER BY r.created_at DESC
                """,
                email=user_email,
            )
            results = []
            for rec in records:
                rv = dict(rec["r"])
                results.append(NotificationOut(
                    id=rv["id"],
                    study_id=rv["study_id"],
                    study_title=rec["study_title"] or "",
                    section=rv["section"],
                    field=rv.get("field"),
                    assigned_by=rv["assigned_by"],
                    assigner_name=rec["assigner_name"] or "",
                    message=rv.get("message"),
                    status=rv["status"],
                    created_at=rv["created_at"],
                ))
            return results

    def get_notification_count(self, user_email: str) -> int:
        """Count pending reviews for a user."""
        with Neo4jConnection.get_session() as session:
            rec = session.run(
                "MATCH (r:Review {assigned_to: $email, status: 'pending'}) RETURN count(r) AS cnt",
                email=user_email,
            ).single()
            return rec["cnt"] if rec else 0

    def approve_review(self, review_id: str, user_email: str, comment: str | None = None) -> ReviewOut:
        """Approve a review (only the assigned reviewer can approve)."""
        return self._action_review(review_id, user_email, ReviewStatus.APPROVED, comment)

    def reject_review(self, review_id: str, user_email: str, comment: str | None = None) -> ReviewOut:
        """Reject a review (only the assigned reviewer can reject)."""
        return self._action_review(review_id, user_email, ReviewStatus.REJECTED, comment)

    def get_all_reviews_for_user(self, user_email: str) -> list[ReviewOut]:
        """Get all reviews (any status) assigned to a user."""
        with Neo4jConnection.get_session() as session:
            records = session.run(
                """
                MATCH (r:Review {assigned_to: $email})
                OPTIONAL MATCH (reviewer:User {email: r.assigned_to})
                OPTIONAL MATCH (assigner:User {email: r.assigned_by})
                OPTIONAL MATCH (s:Study {id: r.study_id})
                RETURN r, reviewer.full_name AS reviewer_name,
                       assigner.full_name AS assigner_name,
                       s.title AS study_title
                ORDER BY r.created_at DESC
                """,
                email=user_email,
            )
            return [self._to_review_out(rec) for rec in records]

    def _action_review(self, review_id: str, user_email: str, new_status: str,
                       comment: str | None) -> ReviewOut:
        now = datetime.now(timezone.utc).isoformat()
        with Neo4jConnection.get_session() as session:
            rec = session.run(
                "MATCH (r:Review {id: $id}) RETURN r", id=review_id,
            ).single()
            if rec is None:
                raise ValueError("Review not found")
            rv = dict(rec["r"])
            if rv["assigned_to"] != user_email:
                raise PermissionError("Only the assigned reviewer can act on this review")
            if rv["status"] != ReviewStatus.PENDING:
                raise ValueError(f"Review is already {rv['status']}")

            session.run(
                """
                MATCH (r:Review {id: $id})
                SET r.status = $status, r.comment = $comment, r.updated_at = $now
                """,
                id=review_id, status=new_status, comment=comment, now=now,
            )

            # Re-fetch with joins
            updated = session.run(
                """
                MATCH (r:Review {id: $id})
                OPTIONAL MATCH (reviewer:User {email: r.assigned_to})
                OPTIONAL MATCH (assigner:User {email: r.assigned_by})
                OPTIONAL MATCH (s:Study {id: r.study_id})
                RETURN r, reviewer.full_name AS reviewer_name,
                       assigner.full_name AS assigner_name,
                       s.title AS study_title
                """,
                id=review_id,
            ).single()

        logger.info(f"Review {review_id} -> {new_status} by {user_email}")
        return self._to_review_out(updated)

    @staticmethod
    def _to_review_out(rec) -> ReviewOut:
        rv = dict(rec["r"])
        return ReviewOut(
            id=rv["id"],
            study_id=rv["study_id"],
            section=rv["section"],
            field=rv.get("field"),
            assigned_by=rv["assigned_by"],
            assigned_to=rv["assigned_to"],
            reviewer_name=rec["reviewer_name"] or "",
            assigner_name=rec["assigner_name"] or "",
            status=rv["status"],
            message=rv.get("message"),
            comment=rv.get("comment"),
            created_at=rv["created_at"],
            updated_at=rv["updated_at"],
            study_title=rec["study_title"] or "",
        )
