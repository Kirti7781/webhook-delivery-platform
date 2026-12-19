from app.models.event import Event
from app.models.endpoint import Endpoint
from app.models.delivery import Delivery
from app.models.outbox import Outbox
def test_create_event_success(client):
    response = client.post(
        "/v1/events/",
        headers={
            "Idempotency-Key": "test-event-001"
        },
        json={
            "event_type": "order.created",
            "payload": {
                "order_id": 101,
                "amount": 500
            }
        }
    )

    assert response.status_code == 202

    data = response.json()

    assert data["status"] == "accepted"
    assert data["event_id"] is not None
    assert data["deliveries_created"] == 0


def test_duplicate_event_returns_same_event_id(client):
    headers = {
        "Idempotency-Key": "duplicate-event-001"
    }

    payload = {
        "event_type": "order.created",
        "payload": {
            "order_id": 201,
            "amount": 750
        }
    }

    first_response = client.post(
        "/v1/events/",
        headers=headers,
        json=payload
    )

    second_response = client.post(
        "/v1/events/",
        headers=headers,
        json=payload
    )

    assert first_response.status_code == 202
    assert second_response.status_code == 202

    first_event_id = first_response.json()["event_id"]
    second_event_id = second_response.json()["event_id"]

    assert first_event_id == second_event_id


def test_same_idempotency_key_with_different_payload_returns_409(client):
    headers = {
        "Idempotency-Key": "conflicting-event-001"
    }

    first_payload = {
        "event_type": "order.created",
        "payload": {
            "order_id": 301,
            "amount": 500
        }
    }

    second_payload = {
        "event_type": "order.created",
        "payload": {
            "order_id": 302,
            "amount": 1000
        }
    }

    first_response = client.post(
        "/v1/events/",
        headers=headers,
        json=first_payload
    )

    second_response = client.post(
        "/v1/events/",
        headers=headers,
        json=second_payload
    )

    assert first_response.status_code == 202
    assert second_response.status_code == 409

    assert second_response.json()["detail"] == (
        "Idempotency key already used with different event data"
    )


def test_missing_idempotency_key_returns_422(client):
    response = client.post(
        "/v1/events/",
        json={
            "event_type": "order.created",
            "payload": {
                "order_id": 401,
                "amount": 250
            }
        }
    )

    assert response.status_code == 422


def test_oversized_event_payload_returns_413(client):
    response = client.post(
        "/v1/events/",
        headers={
            "Idempotency-Key": "oversized-event-001"
        },
        json={
            "event_type": "order.created",
            "payload": {
                "data": "A" * (1024 * 1024)
            }
        }
    )

    assert response.status_code == 413
    assert response.json()["detail"] == (
        "Request body exceeds the 1 MB limit"
    )


def test_event_is_persisted_in_database(client, db_session, test_tenant):
    response = client.post(
        "/v1/events/",
        headers={
            "Idempotency-Key": "persist-event-001"
        },
        json={
            "event_type": "order.created",
            "payload": {
                "order_id": 501,
                "amount": 900
            }
        }
    )

    assert response.status_code == 202

    event = db_session.query(Event).filter(
        Event.idempotency_key == "persist-event-001",
        Event.tenant_id == test_tenant.id
    ).first()

    assert event is not None
    assert event.event_type == "order.created"
    assert event.payload == {
        "order_id": 501,
        "amount": 900
    }


def test_event_creates_delivery_and_outbox(client, db_session, test_tenant):
    endpoint = Endpoint(
        tenant_id=test_tenant.id,
        url="https://example.com/webhook",
        description="Test endpoint",
        is_active=True,
        subscribed_events=["order.created"],
        secret_encrypted="test-encrypted-secret"
    )

    db_session.add(endpoint)
    db_session.flush()

    response = client.post(
        "/v1/events/",
        headers={
            "Idempotency-Key": "delivery-outbox-001"
        },
        json={
            "event_type": "order.created",
            "payload": {
                "order_id": 601,
                "amount": 1200
            }
        }
    )

    assert response.status_code == 202
    assert response.json()["deliveries_created"] == 1

    delivery = db_session.query(Delivery).filter(
        Delivery.event_id == response.json()["event_id"]
    ).first()

    assert delivery is not None
    assert delivery.endpoint_id == endpoint.id
    assert delivery.status == "pending"

    outbox = db_session.query(Outbox).filter(
        Outbox.delivery_id == delivery.id
    ).first()

    assert outbox is not None
    assert outbox.status == "pending"


def test_event_only_creates_delivery_for_matching_subscription(
    client, db_session, test_tenant
):
    endpoint = Endpoint(
        tenant_id=test_tenant.id,
        url="https://example.com/webhook",
        description="Payment endpoint",
        is_active=True,
        subscribed_events=["payment.completed"],
        secret_encrypted="test-encrypted-secret"
    )

    db_session.add(endpoint)
    db_session.flush()

    response = client.post(
        "/v1/events/",
        headers={
            "Idempotency-Key": "subscription-filter-001"
        },
        json={
            "event_type": "order.created",
            "payload": {
                "order_id": 701
            }
        }
    )

    assert response.status_code == 202
    assert response.json()["deliveries_created"] == 0

    deliveries = db_session.query(Delivery).filter(
        Delivery.endpoint_id == endpoint.id
    ).count()

    outbox_records = db_session.query(Outbox).count()

    assert deliveries == 0
    assert outbox_records == 0
