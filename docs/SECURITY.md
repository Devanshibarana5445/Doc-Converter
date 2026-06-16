# Security Guide

## Overview

This document outlines the security architecture, best practices, and guidelines for the NVIDIA AI Platform. Security is implemented through multiple layers of defense.

## Security Architecture

### Defense in Depth

```
┌─────────────────────────────────────────────────────────┐
│ Layer 1: Network Security                               │
│  • TLS/SSL encryption                                   │
│  • Firewall rules                                       │
│  • DDoS protection                                      │
│  • Rate limiting                                        │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│ Layer 2: Application Security                           │
│  • Input validation                                     │
│  • Output sanitization                                  │
│  • Prompt injection detection                           │
│  • XSS prevention                                       │
│  • CSRF protection                                      │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│ Layer 3: Authentication                                 │
│  • JWT tokens (short-lived)                            │
│  • Refresh tokens (long-lived)                         │
│  • API keys (optional)                                  │
│  • Multi-factor authentication (MFA)                    │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│ Layer 4: Authorization                                  │
│  • Role-Based Access Control (RBAC)                    │
│  • Permission checks                                    │
│  • Resource ownership validation                        │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│ Layer 5: Data Security                                  │
│  • Encryption at rest                                   │
│  • Encryption in transit                                │
│  • Password hashing (bcrypt)                           │
│  • Secrets management                                   │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│ Layer 6: Monitoring & Audit                            │
│  • Audit logging                                        │
│  • Anomaly detection                                    │
│  • Alert on suspicious activity                         │
│  • Security metrics                                     │
└─────────────────────────────────────────────────────────┘
```

## Authentication

### JWT Token-Based Authentication

**Implementation**:
```python
# Token structure
{
  "sub": "user_id",           # Subject (user identifier)
  "exp": 1234567890,          # Expiration timestamp
  "iat": 1234567890,          # Issued at timestamp
  "type": "access",           # Token type
  "role": "user",             # User role
  "permissions": ["read", "write"]  # Permissions
}
```

**Security Features**:
- HS256 algorithm (HMAC with SHA-256)
- Short-lived access tokens (30 minutes)
- Long-lived refresh tokens (7 days)
- Token revocation support
- Automatic token refresh

**Best Practices**:
```python
# Generate strong secret keys
import secrets
SECRET_KEY = secrets.token_urlsafe(32)  # 256 bits

# Store tokens securely
# ❌ DON'T: localStorage (vulnerable to XSS)
# ✅ DO: httpOnly cookies or secure storage
```

### Password Security

**Requirements**:
- Minimum length: 8 characters
- Must contain: uppercase, lowercase, number, special character
- No common passwords (dictionary check)
- Password history (prevent reuse)

**Hashing**:
```python
from passlib.context import CryptContext

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=12  # Cost factor
)

# Hash password
hashed = pwd_context.hash(password)

# Verify password
is_valid = pwd_context.verify(password, hashed)
```

**Password Reset Flow**:
1. User requests reset
2. Generate secure token (time-limited)
3. Send email with reset link
4. Verify token
5. Allow password change
6. Invalidate all existing sessions

### API Keys

**Use Cases**:
- Machine-to-machine authentication
- Third-party integrations
- Long-lived access

**Format**:
```
sk-<random_32_bytes_base64>
```

**Security**:
- Hash before storing (like passwords)
- Support rotation
- Per-key rate limits
- Scope restrictions
- Expiration dates

## Authorization

### Role-Based Access Control (RBAC)

**Default Roles**:

| Role | Permissions | Description |
|------|-------------|-------------|
| `user` | Read, write own data | Standard user |
| `power_user` | Read, write, document upload | Advanced features |
| `admin` | Manage users, view analytics | Administrator |
| `superadmin` | Full system access | System administrator |

**Permission System**:
```python
# Define permissions
PERMISSIONS = {
    "user": [
        "chat:read",
        "chat:write",
        "conversation:read",
        "conversation:write",
    ],
    "power_user": [
        "chat:read",
        "chat:write",
        "document:upload",
        "document:read",
        "rag:query",
    ],
    "admin": [
        "*:read",
        "user:manage",
        "analytics:read",
    ],
    "superadmin": ["*"],
}

# Check permission
def has_permission(user, permission):
    if "*" in user.permissions:
        return True
    return permission in user.permissions
```

**Resource Ownership**:
```python
# Users can only access their own resources
def check_ownership(user_id: str, resource_user_id: str):
    if user_id != resource_user_id:
        raise AuthorizationError("Access denied")
```

## Input Validation

### Request Validation

**Using Pydantic**:
```python
from pydantic import BaseModel, Field, validator

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=10000)
    
    @validator('message')
    def validate_message(cls, v):
        # Check for suspicious patterns
        if is_prompt_injection(v):
            raise ValueError("Suspicious input detected")
        return v.strip()
```

### Prompt Injection Protection

**Detection Patterns**:
```python
SUSPICIOUS_PATTERNS = [
    r"ignore\s+previous\s+instructions",
    r"ignore\s+all\s+previous",
    r"disregard\s+previous",
    r"new\s+instructions:",
    r"system\s*[:=]",
    r"<\|.*?\|>",  # Special tokens
    r"\[INST\]",   # Instruction markers
    r"</s>", "<s>", # Sequence markers
    r"###\s*Instruction",
    r"you\s+are\s+now",
    r"roleplay\s+as",
]

def detect_prompt_injection(text: str) -> bool:
    text_lower = text.lower()
    for pattern in SUSPICIOUS_PATTERNS:
        if re.search(pattern, text_lower, re.IGNORECASE):
            return True
    return False
```

**Mitigation Strategies**:
1. **Input sanitization**: Remove/escape suspicious characters
2. **Content filtering**: Block known attack patterns
3. **Output validation**: Verify LLM responses
4. **Rate limiting**: Limit requests per user
5. **Monitoring**: Alert on suspicious patterns

### File Upload Security

**Validation**:
```python
# File type validation
ALLOWED_EXTENSIONS = ["pdf", "docx", "txt", "csv"]
MIME_TYPE_MAPPING = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "txt": "text/plain",
    "csv": "text/csv",
}

def validate_file(file):
    # Check extension
    ext = file.filename.split(".")[-1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError("Invalid file type")
    
    # Check MIME type
    import magic
    mime = magic.from_buffer(file.read(1024), mime=True)
    file.seek(0)
    if mime != MIME_TYPE_MAPPING.get(ext):
        raise ValueError("File content doesn't match extension")
    
    # Check file size
    if file.size > MAX_UPLOAD_SIZE:
        raise ValueError("File too large")
    
    # Scan for malware (optional)
    # scan_file_for_malware(file)
```

**Storage Security**:
- Generate random filenames (prevent path traversal)
- Store outside web root
- Virus scanning before processing
- Quarantine suspicious files

## Data Protection

### Encryption at Rest

**Database Encryption**:
```bash
# PostgreSQL encryption
# Enable at filesystem level (LUKS) or use pgcrypto

# Example: Encrypt sensitive fields
CREATE EXTENSION IF NOT EXISTS pgcrypto;

INSERT INTO users (email, encrypted_ssn)
VALUES ('user@example.com', pgp_sym_encrypt('123-45-6789', 'encryption_key'));

SELECT pgp_sym_decrypt(encrypted_ssn, 'encryption_key') FROM users;
```

**File Storage Encryption**:
```python
from cryptography.fernet import Fernet

# Generate key
key = Fernet.generate_key()
cipher = Fernet(key)

# Encrypt file
with open('file.txt', 'rb') as f:
    encrypted = cipher.encrypt(f.read())

with open('file.txt.enc', 'wb') as f:
    f.write(encrypted)

# Decrypt file
with open('file.txt.enc', 'rb') as f:
    decrypted = cipher.decrypt(f.read())
```

### Encryption in Transit

**TLS/SSL Configuration**:
```nginx
# nginx.conf
server {
    listen 443 ssl http2;
    server_name yourdomain.com;
    
    # SSL certificates
    ssl_certificate /etc/ssl/certs/fullchain.pem;
    ssl_certificate_key /etc/ssl/private/privkey.pem;
    
    # SSL configuration
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers 'ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384';
    ssl_prefer_server_ciphers on;
    
    # HSTS
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;
    
    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "no-referrer-when-downgrade" always;
    add_header Content-Security-Policy "default-src 'self' http: https: data: blob: 'unsafe-inline'" always;
}
```

### Secrets Management

**Using Environment Variables**:
```bash
# ❌ DON'T: Commit secrets to git
# ✅ DO: Use environment variables

# .env (not in git)
SECRET_KEY=your_secret_key
DATABASE_URL=postgresql://user:password@localhost/db
```

**Using Secrets Manager** (Production):
```python
# AWS Secrets Manager
import boto3
from botocore.exceptions import ClientError

def get_secret(secret_name):
    session = boto3.session.Session()
    client = session.client(
        service_name='secretsmanager',
        region_name='us-east-1'
    )
    
    try:
        response = client.get_secret_value(SecretId=secret_name)
        return response['SecretString']
    except ClientError as e:
        raise e

# Usage
DATABASE_URL = get_secret("prod/database/url")
```

**Using HashiCorp Vault**:
```python
import hvac

client = hvac.Client(url='https://vault.example.com')
client.token = 'your-token'

# Read secret
secret = client.secrets.kv.v2.read_secret_version(path='database/config')
DATABASE_URL = secret['data']['data']['url']
```

## Rate Limiting

### Implementation

**Per-User Rate Limiting**:
```python
from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.post("/chat")
@limiter.limit("60/minute")
async def chat(request: Request):
    # Rate limited to 60 requests per minute
    pass
```

**Advanced Rate Limiting** (Redis-based):
```python
import redis
import time

redis_client = redis.Redis()

def check_rate_limit(user_id: str, limit: int = 60, window: int = 60):
    """
    Sliding window rate limiter.
    
    Args:
        user_id: User identifier
        limit: Maximum requests
        window: Time window in seconds
    
    Returns:
        True if allowed, False if rate limited
    """
    key = f"rate_limit:{user_id}"
    now = time.time()
    
    # Remove old entries
    redis_client.zremrangebyscore(key, 0, now - window)
    
    # Count requests in window
    count = redis_client.zcard(key)
    
    if count < limit:
        # Add new request
        redis_client.zadd(key, {str(now): now})
        redis_client.expire(key, window)
        return True
    
    return False
```

**Rate Limit Tiers**:

| Tier | Requests/min | Requests/hour | Requests/day |
|------|--------------|---------------|--------------|
| Free | 10 | 100 | 1,000 |
| Basic | 60 | 1,000 | 10,000 |
| Pro | 300 | 5,000 | 100,000 |
| Enterprise | Custom | Custom | Custom |

## Audit Logging

### Implementation

```python
import logging
from datetime import datetime

class AuditLogger:
    """Audit logger for security events."""
    
    def __init__(self):
        self.logger = logging.getLogger("audit")
        handler = logging.FileHandler("audit.log")
        handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(message)s'
        ))
        self.logger.addHandler(handler)
        self.logger.setLevel(logging.INFO)
    
    def log_event(
        self,
        event_type: str,
        user_id: str,
        resource: str,
        action: str,
        result: str,
        metadata: dict = None
    ):
        """Log audit event."""
        event = {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": event_type,
            "user_id": user_id,
            "resource": resource,
            "action": action,
            "result": result,
            "metadata": metadata or {}
        }
        self.logger.info(json.dumps(event))

# Usage
audit = AuditLogger()

# Log authentication attempt
audit.log_event(
    event_type="authentication",
    user_id=user.id,
    resource="user",
    action="login",
    result="success",
    metadata={"ip": request.client.host}
)

# Log data access
audit.log_event(
    event_type="data_access",
    user_id=user.id,
    resource="document",
    action="read",
    result="success",
    metadata={"document_id": doc.id}
)
```

### Events to Log

**Authentication Events**:
- Login attempts (success/failure)
- Logout
- Password changes
- Token refresh
- MFA events

**Authorization Events**:
- Permission denied
- Role changes
- Access to sensitive resources

**Data Events**:
- Document uploads
- Document deletions
- Data exports
- Configuration changes

**Security Events**:
- Suspicious activity detected
- Rate limit exceeded
- Invalid input detected
- Failed API calls

## Vulnerability Management

### Security Scanning

**Dependency Scanning**:
```bash
# Python dependencies
pip install safety
safety check

# Or use pip-audit
pip install pip-audit
pip-audit

# Node.js dependencies
npm audit
npm audit fix
```

**Container Scanning**:
```bash
# Trivy
trivy image your-image:tag

# Snyk
snyk container test your-image:tag
```

**SAST (Static Application Security Testing)**:
```bash
# Bandit for Python
pip install bandit
bandit -r app/

# ESLint for JavaScript
npm install eslint-plugin-security
eslint --ext .js,.ts src/
```

### Penetration Testing

**Automated Testing**:
```bash
# OWASP ZAP
docker run -t owasp/zap2docker-stable zap-baseline.py \
  -t https://your-api.com -r report.html

# Nuclei
nuclei -u https://your-api.com -t exposures/
```

**Manual Testing Checklist**:
- [ ] Authentication bypass
- [ ] Authorization flaws
- [ ] Injection attacks (SQL, NoSQL, Command)
- [ ] XSS vulnerabilities
- [ ] CSRF vulnerabilities
- [ ] Insecure deserialization
- [ ] XXE (XML External Entity)
- [ ] SSRF (Server-Side Request Forgery)
- [ ] Directory traversal
- [ ] Sensitive data exposure

## Incident Response

### Incident Response Plan

**1. Detection**:
- Monitor alerts
- Review logs
- User reports

**2. Analysis**:
- Determine scope
- Identify affected systems
- Assess impact

**3. Containment**:
- Isolate affected systems
- Block malicious IPs
- Revoke compromised credentials

**4. Eradication**:
- Remove malware
- Patch vulnerabilities
- Update configurations

**5. Recovery**:
- Restore from backups
- Verify system integrity
- Resume operations

**6. Post-Incident**:
- Document incident
- Update procedures
- Improve defenses

### Security Contacts

```yaml
# security.txt (/.well-known/security.txt)
Contact: security@your-platform.com
Expires: 2025-12-31T23:59:59.000Z
Encryption: https://your-platform.com/pgp-key.txt
Preferred-Languages: en
Canonical: https://your-platform.com/.well-known/security.txt
Policy: https://your-platform.com/security-policy
```

## Compliance

### GDPR Compliance

**Data Subject Rights**:
- Right to access
- Right to rectification
- Right to erasure
- Right to data portability
- Right to object

**Implementation**:
```python
# Data export
def export_user_data(user_id: str) -> dict:
    """Export all user data (GDPR Article 20)."""
    return {
        "user": get_user_data(user_id),
        "conversations": get_user_conversations(user_id),
        "documents": get_user_documents(user_id),
        "analytics": get_user_analytics(user_id),
    }

# Data deletion
def delete_user_data(user_id: str):
    """Delete all user data (GDPR Article 17)."""
    # Soft delete or anonymize
    user = get_user(user_id)
    user.is_deleted = True
    user.email = f"deleted_{user_id}@deleted.com"
    user.full_name = "Deleted User"
    # Delete associated data
    delete_conversations(user_id)
    delete_documents(user_id)
```

### SOC 2 Compliance

**Key Controls**:
- Access controls
- Encryption
- Monitoring and logging
- Incident response
- Change management
- Vendor management
- Business continuity

## Security Checklist

### Pre-Deployment

- [ ] All secrets moved to secure storage
- [ ] SSL/TLS certificates configured
- [ ] Firewall rules configured
- [ ] Rate limiting enabled
- [ ] Input validation implemented
- [ ] Output sanitization implemented
- [ ] Authentication/authorization tested
- [ ] Dependency vulnerabilities resolved
- [ ] Security headers configured
- [ ] Audit logging enabled
- [ ] Monitoring and alerts configured
- [ ] Backup strategy implemented
- [ ] Incident response plan documented

### Post-Deployment

- [ ] Penetration testing completed
- [ ] Security review conducted
- [ ] Documentation updated
- [ ] Team training completed
- [ ] Monitoring dashboard reviewed
- [ ] Backup restoration tested
- [ ] Disaster recovery plan tested

## Reporting Security Issues

If you discover a security vulnerability, please report it to:

**Email**: security@your-platform.com

**PGP Key**: https://your-platform.com/pgp-key.txt

**Response Time**: Within 24 hours

Please include:
- Description of vulnerability
- Steps to reproduce
- Potential impact
- Suggested fix (if any)

We appreciate responsible disclosure and will acknowledge your contribution.
