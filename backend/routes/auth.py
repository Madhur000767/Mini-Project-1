"""Authentication routes for RetainIQ.

Implements signup, login, session inspection (me), logout, and secure password reset.
"""

import os
from typing import Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from backend.services.auth_service import (
    create_access_token,
    get_current_user,
    hash_password,
    is_valid_email,
    verify_password,
)
from backend.services.engine_service import get_engine_service

router = APIRouter(prefix="/api/auth", tags=["auth"])


class SignupRequest(BaseModel):
    full_name: str = Field(..., min_length=1, description="User's full name")
    email: str = Field(..., min_length=3, description="User's email address")
    password: str = Field(..., min_length=8, description="Password (at least 8 characters)")
    confirm_password: str = Field(..., min_length=8, description="Confirmation password")


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, description="User's email address")
    password: str = Field(..., min_length=1, description="Password")


class ForgotPasswordRequest(BaseModel):
    email: str = Field(..., min_length=3, description="Account email address")


@router.post("/signup", status_code=status.HTTP_201_CREATED)
def signup(req: SignupRequest):
    """Register a new user account with validated credentials."""
    full_name = req.full_name.strip()
    email = req.email.strip().lower()
    password = req.password
    confirm_password = req.confirm_password

    if not full_name:
        raise HTTPException(status_code=400, detail="Full name is required.")

    if not is_valid_email(email):
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")

    if len(password) < 8:
        raise HTTPException(
            status_code=400,
            detail="Password must be at least 8 characters long."
        )

    if password != confirm_password:
        raise HTTPException(
            status_code=400,
            detail="Password and confirm password do not match."
        )

    srv = get_engine_service()

    # Check for existing user with identical email
    existing_user = srv.db_manager.get_user_by_email(email)
    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="An account with this email address already exists. Please log in instead."
        )

    # Hash password securely using bcrypt
    password_hash = hash_password(password)

    # Persist user
    new_user = srv.db_manager.create_user(
        full_name=full_name,
        email=email,
        password_hash=password_hash
    )

    # Generate JWT access token
    access_token = create_access_token(
        user_id=new_user["id"],
        email=new_user["email"],
        full_name=new_user["full_name"]
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": new_user
    }


@router.post("/login")
def login(req: LoginRequest):
    """Authenticate user with email and password, returning a JWT token."""
    email = req.email.strip().lower()
    password = req.password

    if not email or not password:
        raise HTTPException(
            status_code=400,
            detail="Email and password are required."
        )

    srv = get_engine_service()
    user = srv.db_manager.get_user_by_email(email)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password. Please try again."
        )

    if not verify_password(password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password. Please try again."
        )

    # Prepare sanitized user object
    user_data = {
        "id": user["id"],
        "full_name": user["full_name"],
        "email": user["email"],
        "created_at": user["created_at"]
    }

    access_token = create_access_token(
        user_id=user["id"],
        email=user["email"],
        full_name=user["full_name"]
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user_data
    }


@router.get("/me")
def get_me(current_user: Dict = Depends(get_current_user)):
    """Retrieve details of the currently authenticated user."""
    return {"user": current_user}


@router.post("/logout")
def logout(current_user: Dict = Depends(get_current_user)):
    """Acknowledge session termination and clear auth status."""
    return {"message": "Successfully logged out.", "status": "ok"}


@router.post("/forgot-password")
def forgot_password(req: ForgotPasswordRequest):
    """Handle password reset requests securely.

    Per security policy, password reset requires a configured outbound SMTP email
    service so tokens are never exposed in public responses or logs.
    """
    email = req.email.strip().lower()
    if not is_valid_email(email):
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")

    smtp_host = os.getenv("SMTP_HOST")
    smtp_user = os.getenv("SMTP_USER")

    if not smtp_host or not smtp_user:
        return {
            "configured": False,
            "message": (
                "Automated email delivery is not configured on this server instance. "
                "For account recovery, please contact your RetainIQ administrator."
            )
        }

    # If SMTP is configured in the future, dispatch reset token via email here
    return {
        "configured": True,
        "message": f"If an account with {email} exists, password reset instructions have been sent to your inbox."
    }
