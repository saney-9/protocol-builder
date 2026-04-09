"""Authentication API routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.services.auth_service import (
    AuthService, RegisterRequest, LoginRequest, UserOut, TokenOut, UserRole,
    ChangePasswordRequest, UpdateProfileRequest,
)

router = APIRouter(prefix="/auth", tags=["Auth"])
auth_service = AuthService()
security = HTTPBearer(auto_error=False)


def get_current_user(creds: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """Decode JWT and return user payload. Raises 401 if invalid."""
    if creds is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    payload = auth_service.verify_token(creds.credentials)
    if payload is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    return payload


def require_role(*roles: str):
    """Dependency factory: ensures current user has one of the allowed roles."""
    def checker(user: dict = Depends(get_current_user)):
        if user.get("role") not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                                detail=f"Requires role: {', '.join(roles)}")
        return user
    return checker


@router.post("/register", response_model=UserOut)
def register(req: RegisterRequest, user: dict = Depends(require_role(UserRole.ADMIN))):
    """Register a new user (admin only)."""
    try:
        return auth_service.create_user(req)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


@router.post("/login", response_model=TokenOut)
def login(req: LoginRequest):
    """Authenticate and receive a JWT token."""
    result = auth_service.authenticate(req)
    if result is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Invalid email or password")
    return result


@router.get("/me", response_model=UserOut)
def me(user: dict = Depends(get_current_user)):
    """Get current authenticated user profile."""
    u = auth_service.get_user_by_id(user["sub"])
    if u is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return u


@router.get("/users", response_model=list[UserOut])
def list_users(user: dict = Depends(require_role(UserRole.ADMIN))):
    """List all users (admin only)."""
    return auth_service.list_users()


@router.get("/reviewers", response_model=list[UserOut])
def list_reviewers(user: dict = Depends(get_current_user)):
    """List all users available as reviewers (any authenticated user)."""
    return auth_service.list_users()


@router.post("/change-password")
def change_password(req: ChangePasswordRequest, user: dict = Depends(get_current_user)):
    """Change the current user's password."""
    success = auth_service.change_password(user["sub"], req.current_password, req.new_password)
    if not success:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="Current password is incorrect")
    return {"message": "Password changed successfully"}


@router.put("/profile", response_model=UserOut)
def update_profile(req: UpdateProfileRequest, user: dict = Depends(get_current_user)):
    """Update current user's profile (name, email)."""
    try:
        result = auth_service.update_profile(user["sub"], req.full_name, req.email)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return result
