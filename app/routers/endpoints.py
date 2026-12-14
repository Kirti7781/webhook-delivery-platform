from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends, HTTPException
from uuid import UUID
from app.db.dependencies import get_db
from app.core.auth import get_current_tenant
from app.models.endpoint import Endpoint
from app.models.tenant import Tenant
from app.schemas.endpoint import EndpointCreate, EndpointResponse
from app.schemas.endpoint import EndpointUpdate

router = APIRouter(
    prefix="/v1/endpoints",
    tags=["Endpoints"]
)

@router.post("/", response_model=EndpointResponse, status_code=201)
def create_endpoint(
    endpoint_data: EndpointCreate,
    db: Session = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant)
):
    new_endpoint = Endpoint(
        tenant_id=current_tenant.id,
        url=str(endpoint_data.url),
        subscribed_events=endpoint_data.subscribed_events,
        secret_encrypted="temporary-secret"
    )

    db.add(new_endpoint)
    db.commit()
    db.refresh(new_endpoint)

    return new_endpoint


@router.get("/", response_model=list[EndpointResponse])
def get_endpoints(
    db: Session = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant)
):
    endpoints = db.query(Endpoint).filter(
        Endpoint.tenant_id == current_tenant.id
    ).all()

    return endpoints

@router.patch("/{endpoint_id}", response_model=EndpointResponse)
def update_endpoint(
    endpoint_id: UUID,
    endpoint_data: EndpointUpdate,
    db: Session = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant)
):
    endpoint = db.query(Endpoint).filter(
        Endpoint.id == endpoint_id,
        Endpoint.tenant_id == current_tenant.id
    ).first()

    if endpoint is None:
        raise HTTPException(
            status_code=404,
            detail="Endpoint not found"
        )

    update_data = endpoint_data.model_dump(
    exclude_unset=True,
    exclude_none=True
)

    if "url" in update_data:
        endpoint.url = str(update_data["url"])

    if "subscribed_events" in update_data:
        endpoint.subscribed_events = update_data["subscribed_events"]

    if "is_active" in update_data:
        endpoint.is_active = update_data["is_active"]

    db.commit()
    db.refresh(endpoint)

    return endpoint

@router.delete("/{endpoint_id}", status_code=204)
def delete_endpoint(
    endpoint_id: UUID,
    db: Session = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant)
):
    endpoint = db.query(Endpoint).filter(
        Endpoint.id == endpoint_id,
        Endpoint.tenant_id == current_tenant.id
    ).first()

    if endpoint is None:
        raise HTTPException(
            status_code=404,
            detail="Endpoint not found"
        )

    db.delete(endpoint)
    db.commit()

    return None