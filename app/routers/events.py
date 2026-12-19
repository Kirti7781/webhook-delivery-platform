
from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.db.dependencies import get_db
from app.core.auth import get_current_tenant

from app.models.event import Event
from app.models.delivery import Delivery
from app.models.outbox import Outbox
from app.models.endpoint import Endpoint
from app.models.tenant import Tenant
from sqlalchemy.exc import IntegrityError
from app.schemas.event import EventCreate, EventResponse


router = APIRouter(
    prefix="/v1/events",
    tags=["Events"]
)


def get_existing_event_response(
    db: Session,
    existing_event: Event,
    event_data: EventCreate
):
    if (
        existing_event.event_type != event_data.event_type
        or existing_event.payload != event_data.payload
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Idempotency key already used with different event data"
        )

    existing_deliveries = db.query(Delivery).filter(
        Delivery.event_id == existing_event.id
    ).count()

    return EventResponse(
        event_id=str(existing_event.id),
        status="accepted",
        deliveries_created=existing_deliveries
    )


@router.post(
    "/",
    response_model=EventResponse,
    status_code=status.HTTP_202_ACCEPTED
)
def create_event(
    event_data: EventCreate,
    idempotency_key: str = Header(
        ...,
        alias="Idempotency-Key",
        min_length=1,
        max_length=255
    ),
    db: Session = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant)
):
    existing_event = db.query(Event).filter(
        Event.tenant_id == current_tenant.id,
        Event.idempotency_key == idempotency_key
    ).first()

    if existing_event:
        return get_existing_event_response(
            db, existing_event, event_data
        )

    subscribed_endpoints = db.query(Endpoint).filter(
        Endpoint.tenant_id == current_tenant.id,
        Endpoint.is_active.is_(True)
    ).all()

    subscribed_endpoints = [
        endpoint for endpoint in subscribed_endpoints
        if event_data.event_type in endpoint.subscribed_events
    ]

    new_event = Event(
        tenant_id=current_tenant.id,
        event_type=event_data.event_type,
        payload=event_data.payload,
        idempotency_key=idempotency_key
        )
    try:
        db.add(new_event)
        db.flush()

        new_deliveries = []

        for endpoint in subscribed_endpoints:
            delivery = Delivery(
                event_id=new_event.id,
                endpoint_id=endpoint.id,
                status="pending",
                attempts=0
            )

            db.add(delivery)
            new_deliveries.append(delivery)

        db.flush()

        for delivery in new_deliveries:
            outbox_record = Outbox(
                delivery_id=delivery.id,
                status="pending",
                publish_attempts=0
            )

            db.add(outbox_record)

        db.commit()

    except IntegrityError as error:
        db.rollback()

        constraint_name = getattr(
            getattr(error.orig, "diag", None),
            "constraint_name",
            None
        )

        if constraint_name != "uq_event_tenant_idempotency":
            raise

        existing_event = db.query(Event).filter(
            Event.tenant_id == current_tenant.id,
            Event.idempotency_key == idempotency_key
        ).first()

        if existing_event is None:
            raise

        return get_existing_event_response(
            db, existing_event, event_data
        )
    return EventResponse(
        event_id=str(new_event.id),
        status="accepted",
        deliveries_created=len(new_deliveries)
    )
