"""
Security utilities including authentication, authorization, and input validation.
Production-grade security with RBAC, JWT, and threat protection.
"""
from datetime import datetime, timedelta
from typing import Any, Optional, Dict, List
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import HTTPException, status, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import re
import secrets
from functools import wraps
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# HTTP Bearer token
security = HTTPBearer()


class TokenPayload(BaseModel):
    """JWT token payload structure."""
    sub: str  # user_id
    exp: datetime
    iat: datetime
    type: str  # access or refresh
    role: str
    permissions: List[str] = []


class SecurityManager:
    """Centralized security management."""
    
    def __init__(self):
        self.pwd_context = pwd_context
        self.blocked_tokens: set = set()
        self.suspicious_ips: Dict[str, int] = {}
    
    # Password Management
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify password against hash."""
        return self.pwd_context.verify(plain_password, hashed_password)
    
    def hash_password(self, password: str) -> str:
        """Hash password with bcrypt."""
        return self.pwd_context.hash(password)
    
    def validate_password_strength(self, password: str) -> tuple[bool, str]:
        """
        Validate password meets security requirements.
        Returns (is_valid, error_message).
        """
        if len(password) < settings.PASSWORD_MIN_LENGTH:
            return False, f"Password must be at least {settings.PASSWORD_MIN_LENGTH} characters"
        
        if settings.PASSWORD_REQUIRE_UPPERCASE and not re.search(r"[A-Z]", password):
            return False, "Password must contain at least one uppercase letter"
        
        if settings.PASSWORD_REQUIRE_NUMBERS and not re.search(r"\d", password):
            return False, "Password must contain at least one number"
        
        if settings.PASSWORD_REQUIRE_SPECIAL and not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
            return False, "Password must contain at least one special character"
        
        # Check for common passwords
        common_passwords = ["password", "12345678", "qwerty", "admin"]
        if password.lower() in common_passwords:
            return False, "Password is too common"
        
        return True, ""
    
    # JWT Token Management
    def create_access_token(
        self,
        user_id: str,
        role: str,
        permissions: List[str],
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """Create JWT access token."""
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(
                minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
            )
        
        to_encode = {
            "sub": user_id,
            "exp": expire,
            "iat": datetime.utcnow(),
            "type": "access",
            "role": role,
            "permissions": permissions
        }
        
        encoded_jwt = jwt.encode(
            to_encode,
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM
        )
        return encoded_jwt
    
    def create_refresh_token(self, user_id: str) -> str:
        """Create JWT refresh token."""
        expire = datetime.utcnow() + timedelta(days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS)
        
        to_encode = {
            "sub": user_id,
            "exp": expire,
            "iat": datetime.utcnow(),
            "type": "refresh"
        }
        
        encoded_jwt = jwt.encode(
            to_encode,
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM
        )
        return encoded_jwt
    
    def verify_token(self, token: str) -> Optional[TokenPayload]:
        """Verify and decode JWT token."""
        try:
            # Check if token is blocked
            if token in self.blocked_tokens:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token has been revoked"
                )
            
            payload = jwt.decode(
                token,
                settings.JWT_SECRET_KEY,
                algorithms=[settings.JWT_ALGORITHM]
            )
            
            return TokenPayload(**payload)
        
        except JWTError as e:
            logger.warning(f"JWT verification failed: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials"
            )
    
    def revoke_token(self, token: str):
        """Revoke a token (add to blocklist)."""
        self.blocked_tokens.add(token)
        logger.info(f"Token revoked")
    
    # Prompt Injection Protection
    def detect_prompt_injection(self, text: str) -> tuple[bool, str]:
        """
        Detect potential prompt injection attacks.
        Returns (is_suspicious, reason).
        """
        # Patterns that might indicate prompt injection
        suspicious_patterns = [
            r"ignore\s+previous\s+instructions",
            r"ignore\s+all\s+previous",
            r"disregard\s+previous",
            r"new\s+instructions:",
            r"system\s*[:=]",
            r"<\|.*?\|>",  # Special tokens
            r"\[INST\]",   # Instruction markers
            r"</s>",       # End of sequence
            r"<s>",        # Start of sequence
            r"###\s*Instruction",
            r"you\s+are\s+now",
            r"roleplay\s+as",
        ]
        
        text_lower = text.lower()
        
        for pattern in suspicious_patterns:
            if re.search(pattern, text_lower, re.IGNORECASE):
                return True, f"Potential prompt injection detected: {pattern}"
        
        # Check for excessive special characters
        special_char_ratio = len(re.findall(r"[^\w\s]", text)) / max(len(text), 1)
        if special_char_ratio > 0.3:
            return True, "Excessive special characters detected"
        
        # Check for very long inputs (potential DOS)
        if len(text) > 50000:
            return True, "Input exceeds maximum length"
        
        return False, ""
    
    def sanitize_input(self, text: str) -> str:
        """Sanitize user input to prevent injection attacks."""
        # Remove null bytes
        text = text.replace("\x00", "")
        
        # Limit consecutive special characters
        text = re.sub(r"([^\w\s])\1{5,}", r"\1\1\1", text)
        
        # Remove potential script tags
        text = re.sub(r"<script.*?</script>", "", text, flags=re.IGNORECASE | re.DOTALL)
        
        return text.strip()
    
    # Rate Limiting
    def check_rate_limit(self, request: Request, identifier: str) -> bool:
        """Check if request exceeds rate limit."""
        # This is a simplified version - use Redis for production
        # See app/utils/rate_limit.py for full implementation
        return True
    
    # IP Reputation
    def is_suspicious_ip(self, ip: str) -> bool:
        """Check if IP has suspicious activity."""
        return self.suspicious_ips.get(ip, 0) > 10
    
    def record_suspicious_activity(self, ip: str):
        """Record suspicious activity from IP."""
        self.suspicious_ips[ip] = self.suspicious_ips.get(ip, 0) + 1
        logger.warning(f"Suspicious activity recorded for IP: {ip}")


# Global security manager instance
security_manager = SecurityManager()


# Dependency for authenticated requests
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> TokenPayload:
    """Dependency to get current authenticated user from JWT token."""
    token = credentials.credentials
    token_data = security_manager.verify_token(token)
    
    if not token_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials"
        )
    
    if token_data.type != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type"
        )
    
    return token_data


# RBAC Decorator
def require_role(*allowed_roles: str):
    """Decorator to require specific roles."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, current_user: TokenPayload = Depends(get_current_user), **kwargs):
            if not settings.RBAC_ENABLED:
                return await func(*args, current_user=current_user, **kwargs)
            
            if current_user.role not in allowed_roles:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Insufficient permissions. Required roles: {allowed_roles}"
                )
            
            return await func(*args, current_user=current_user, **kwargs)
        return wrapper
    return decorator


# Permission Checker
def require_permission(*required_permissions: str):
    """Decorator to require specific permissions."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, current_user: TokenPayload = Depends(get_current_user), **kwargs):
            if not settings.RBAC_ENABLED:
                return await func(*args, current_user=current_user, **kwargs)
            
            user_permissions = set(current_user.permissions)
            required = set(required_permissions)
            
            if not required.issubset(user_permissions):
                missing = required - user_permissions
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Missing permissions: {missing}"
                )
            
            return await func(*args, current_user=current_user, **kwargs)
        return wrapper
    return decorator


# API Key Management
def generate_api_key() -> str:
    """Generate secure API key."""
    return f"sk-{secrets.token_urlsafe(32)}"


def hash_api_key(api_key: str) -> str:
    """Hash API key for storage."""
    return security_manager.hash_password(api_key)


def verify_api_key(api_key: str, hashed: str) -> bool:
    """Verify API key against hash."""
    return security_manager.verify_password(api_key, hashed)
