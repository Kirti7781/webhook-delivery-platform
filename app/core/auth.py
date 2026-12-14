
import secrets

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.db.dependencies import get_db
from app.models.api_key import APIKey
from app.models.tenant import Tenant
from app.core.security import hash_api_key


bearer_scheme = HTTPBearer()


def get_current_tenant(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db)
):
    # 1. Extract the original API key
    raw_api_key = credentials.credentials

    # 2. Hash the received API key
    key_hash = hash_api_key(raw_api_key)

    # 3. Find the matching API key in database
    api_key_record = db.query(APIKey).filter(
        APIKey.key_hash == key_hash
    ).first()

    # 4. Reject invalid or revoked keys
    if api_key_record is None or api_key_record.revoked_at is not None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or revoked API key"
        )

    # 5. Find the associated tenant
    tenant = db.query(Tenant).filter(
        Tenant.id == api_key_record.tenant_id
    ).first()

    if tenant is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tenant not found"
        )

    # 6. Return the authenticated tenant
    return tenant
