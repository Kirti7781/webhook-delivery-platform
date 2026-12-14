
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.dependencies import get_db
from app.models.tenant import Tenant
from app.models.api_key import APIKey
from app.schemas.tenant import TenantCreate, TenantResponse
from app.core.security import generate_api_key, hash_api_key
from app.core.auth import get_current_tenant


router = APIRouter(
    prefix="/v1/tenants",
    tags=["Tenants"]
)


@router.post("/", response_model=TenantResponse, status_code=201)
def create_tenant(
    tenant_data: TenantCreate,
    db: Session = Depends(get_db)
):
    # 1. Create the tenant
    new_tenant = Tenant(
        name=tenant_data.name
    )

    db.add(new_tenant)

    # 2. Insert tenant so its ID is available
    db.flush()

    # 3. Generate the original API key
    raw_api_key = generate_api_key()

    # 4. Hash the API key
    key_hash = hash_api_key(raw_api_key)

    # 5. Create API key database record
    new_api_key = APIKey(
        tenant_id=new_tenant.id,
        name="Default API Key",
        key_hash=key_hash
    )

    db.add(new_api_key)

    # 6. Commit both records together
    db.commit()

    db.refresh(new_tenant)

    # 7. Return original key only once
    return {
        "id": new_tenant.id,
        "name": new_tenant.name,
        "api_key": raw_api_key
    }


@router.get("/me")
def get_my_tenant(
    current_tenant: Tenant = Depends(get_current_tenant)
):
    return {
        "tenant_id": str(current_tenant.id),
        "name": current_tenant.name
    }
