"""Authentication service — JWT tokens and user management in Neo4j."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import bcrypt
from jose import JWTError, jwt
from loguru import logger
from pydantic import BaseModel, Field

from app.config import settings
from app.core.database import Neo4jConnection


def _hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))


# ── Models ────────────────────────────────────────────────────────────────────

class UserRole:
    ADMIN = "admin"
    MEDICAL_WRITER = "medical_writer"
    REVIEWER = "reviewer"
    VIEWER = "viewer"

ALL_ROLES = [UserRole.ADMIN, UserRole.MEDICAL_WRITER, UserRole.REVIEWER, UserRole.VIEWER]


class RegisterRequest(BaseModel):
    email: str
    full_name: str
    password: str = Field(..., min_length=6)
    role: str = UserRole.VIEWER


class LoginRequest(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    created_at: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    full_name: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=6)


class UpdateProfileRequest(BaseModel):
    full_name: str | None = None
    email: str | None = None


# ── Service ───────────────────────────────────────────────────────────────────

class AuthService:

    def create_user(self, req: RegisterRequest) -> UserOut:
        hashed = _hash_password(req.password)
        user_id = str(uuid4())
        now = datetime.now(timezone.utc).isoformat()

        with Neo4jConnection.get_session() as session:
            # Check for existing user
            existing = session.run(
                "MATCH (u:User {email: $email}) RETURN u", email=req.email
            ).single()
            if existing:
                raise ValueError("User with this email already exists")

            session.run(
                """
                CREATE (u:User {
                    id: $id, email: $email, full_name: $full_name,
                    hashed_password: $hashed, role: $role, created_at: $now
                })
                """,
                id=user_id, email=req.email, full_name=req.full_name,
                hashed=hashed, role=req.role, now=now,
            )

        logger.info(f"User created: {req.email} ({req.role})")
        return UserOut(id=user_id, email=req.email, full_name=req.full_name,
                       role=req.role, created_at=now)

    def authenticate(self, req: LoginRequest) -> TokenOut | None:
        with Neo4jConnection.get_session() as session:
            rec = session.run(
                "MATCH (u:User {email: $email}) RETURN u", email=req.email
            ).single()

        if rec is None:
            return None

        user = dict(rec["u"])
        if not _verify_password(req.password, user["hashed_password"]):
            return None

        token = self._create_token(user["id"], user["email"], user["role"])
        return TokenOut(access_token=token, role=user["role"], full_name=user["full_name"])

    def get_user_by_id(self, user_id: str) -> UserOut | None:
        with Neo4jConnection.get_session() as session:
            rec = session.run(
                "MATCH (u:User {id: $id}) RETURN u", id=user_id
            ).single()
        if rec is None:
            return None
        u = dict(rec["u"])
        return UserOut(id=u["id"], email=u["email"], full_name=u["full_name"],
                       role=u["role"], created_at=u["created_at"])

    def list_users(self) -> list[UserOut]:
        with Neo4jConnection.get_session() as session:
            records = session.run("MATCH (u:User) RETURN u ORDER BY u.created_at")
            return [
                UserOut(id=r["u"]["id"], email=r["u"]["email"],
                        full_name=r["u"]["full_name"], role=r["u"]["role"],
                        created_at=r["u"]["created_at"])
                for r in records
            ]

    def verify_token(self, token: str) -> dict | None:
        try:
            payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
            return payload
        except JWTError:
            return None

    def _create_token(self, user_id: str, email: str, role: str) -> str:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
        payload = {"sub": user_id, "email": email, "role": role, "exp": expire}
        return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)

    def seed_admin(self):
        """Create default admin user if none exists."""
        with Neo4jConnection.get_session() as session:
            rec = session.run("MATCH (u:User {role: 'admin'}) RETURN u LIMIT 1").single()
        if rec is None:
            self.create_user(RegisterRequest(
                email="admin@protocol.local",
                full_name="System Administrator",
                password="admin123",
                role=UserRole.ADMIN,
            ))
            logger.info("Default admin user seeded: admin@protocol.local / admin123")

    def change_password(self, user_id: str, current_password: str, new_password: str) -> bool:
        """Change a user's password after verifying the current one."""
        with Neo4jConnection.get_session() as session:
            rec = session.run("MATCH (u:User {id: $id}) RETURN u", id=user_id).single()
            if rec is None:
                return False
            user = dict(rec["u"])
            if not _verify_password(current_password, user["hashed_password"]):
                return False
            new_hashed = _hash_password(new_password)
            session.run(
                "MATCH (u:User {id: $id}) SET u.hashed_password = $hashed",
                id=user_id, hashed=new_hashed,
            )
        logger.info(f"Password changed for user {user_id}")
        return True

    def update_profile(self, user_id: str, full_name: str | None, email: str | None) -> UserOut | None:
        """Update user profile (name and/or email)."""
        with Neo4jConnection.get_session() as session:
            rec = session.run("MATCH (u:User {id: $id}) RETURN u", id=user_id).single()
            if rec is None:
                return None
            updates = []
            params: dict = {"id": user_id}
            if full_name:
                updates.append("u.full_name = $full_name")
                params["full_name"] = full_name
            if email:
                # Check email uniqueness
                existing = session.run(
                    "MATCH (u:User {email: $email}) WHERE u.id <> $id RETURN u",
                    email=email, id=user_id,
                ).single()
                if existing:
                    raise ValueError("Email already in use by another user")
                updates.append("u.email = $email")
                params["email"] = email
            if updates:
                session.run(f"MATCH (u:User {{id: $id}}) SET {', '.join(updates)}", **params)
            rec = session.run("MATCH (u:User {id: $id}) RETURN u", id=user_id).single()
            u = dict(rec["u"])
            return UserOut(id=u["id"], email=u["email"], full_name=u["full_name"],
                           role=u["role"], created_at=u["created_at"])
