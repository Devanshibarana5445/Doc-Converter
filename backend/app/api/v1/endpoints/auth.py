"""
Authentication endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import timedelta
import logging

from app.core.security import (
    security_manager,
    get_current_user,
    TokenPayload
)
from app.core.config import settings
from app.db.session import get_db
from app.models.user import User
from app.schemas.user import (
    UserCreate,
    UserLogin,
    UserResponse,
    Token,
    TokenRefresh,
    TokenResponse,
    UserUpdatePassword
)
from app.core.exceptions import (
    InvalidCredentialsError,
    UserAlreadyExistsError,
    WeakPasswordError
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Register a new user.
    
    - **email**: Valid email address
    - **password**: Strong password meeting requirements
    - **full_name**: Optional full name
    """
    # Check if user already exists
    result = await db.execute(
        select(User).where(User.email == user_data.email)
    )
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        raise UserAlreadyExistsError(user_data.email)
    
    # Validate password strength
    is_valid, error_msg = security_manager.validate_password_strength(user_data.password)
    if not is_valid:
        raise WeakPasswordError(error_msg)
    
    # Create user
    hashed_password = security_manager.hash_password(user_data.password)
    
    new_user = User(
        email=user_data.email,
        hashed_password=hashed_password,
        full_name=user_data.full_name,
        role=settings.DEFAULT_USER_ROLE,
        permissions=[]
    )
    
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    
    logger.info(f"New user registered: {new_user.email}")
    
    return new_user


@router.post("/login", response_model=Token)
async def login(
    credentials: UserLogin,
    db: AsyncSession = Depends(get_db)
):
    """
    Login with email and password.
    
    Returns JWT access token and refresh token.
    """
    # Find user
    result = await db.execute(
        select(User).where(User.email == credentials.email)
    )
    user = result.scalar_one_or_none()
    
    # Verify user exists and password is correct
    if not user or not security_manager.verify_password(
        credentials.password,
        user.hashed_password
    ):
        logger.warning(f"Failed login attempt for: {credentials.email}")
        raise InvalidCredentialsError()
    
    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled"
        )
    
    # Update last login
    user.update_last_login()
    await db.commit()
    
    # Generate tokens
    access_token = security_manager.create_access_token(
        user_id=str(user.id),
        role=user.role,
        permissions=user.permissions,
        expires_delta=timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    
    refresh_token = security_manager.create_refresh_token(
        user_id=str(user.id)
    )
    
    logger.info(f"User logged in: {user.email}")
    
    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    token_data: TokenRefresh,
    db: AsyncSession = Depends(get_db)
):
    """
    Refresh access token using refresh token.
    """
    # Verify refresh token
    payload = security_manager.verify_token(token_data.refresh_token)
    
    if payload.type != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type"
        )
    
    # Get user
    result = await db.execute(
        select(User).where(User.id == payload.sub)
    )
    user = result.scalar_one_or_none()
    
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive"
        )
    
    # Generate new access token
    access_token = security_manager.create_access_token(
        user_id=str(user.id),
        role=user.role,
        permissions=user.permissions
    )
    
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )


@router.post("/logout")
async def logout(
    current_user: TokenPayload = Depends(get_current_user)
):
    """
    Logout current user (invalidate token).
    """
    # In production, add token to Redis blacklist
    # For now, client should delete the token
    
    logger.info(f"User logged out: {current_user.sub}")
    
    return {"message": "Successfully logged out"}


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: TokenPayload = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get current user information.
    """
    result = await db.execute(
        select(User).where(User.id == current_user.sub)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return user


@router.put("/me", response_model=UserResponse)
async def update_current_user(
    user_update: UserUpdatePassword,
    current_user: TokenPayload = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update current user information.
    """
    result = await db.execute(
        select(User).where(User.id == current_user.sub)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Verify current password
    if not security_manager.verify_password(
        user_update.current_password,
        user.hashed_password
    ):
        raise InvalidCredentialsError()
    
    # Validate new password
    is_valid, error_msg = security_manager.validate_password_strength(
        user_update.new_password
    )
    if not is_valid:
        raise WeakPasswordError(error_msg)
    
    # Update password
    user.hashed_password = security_manager.hash_password(user_update.new_password)
    
    await db.commit()
    await db.refresh(user)
    
    logger.info(f"User password updated: {user.email}")
    
    return user


@router.post("/change-password")
async def change_password(
    password_data: UserUpdatePassword,
    current_user: TokenPayload = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Change user password.
    """
    result = await db.execute(
        select(User).where(User.id == current_user.sub)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Verify current password
    if not security_manager.verify_password(
        password_data.current_password,
        user.hashed_password
    ):
        raise InvalidCredentialsError()
    
    # Validate new password
    is_valid, error_msg = security_manager.validate_password_strength(
        password_data.new_password
    )
    if not is_valid:
        raise WeakPasswordError(error_msg)
    
    # Update password
    user.hashed_password = security_manager.hash_password(password_data.new_password)
    
    await db.commit()
    
    logger.info(f"User changed password: {user.email}")
    
    return {"message": "Password changed successfully"}
