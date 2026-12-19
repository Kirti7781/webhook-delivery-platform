from fastapi import FastAPI

from app.routers.tenants import router as tenants_router
from app.routers.endpoints import router as endpoints_router
from app.routers.events import router as events_router
from app.core.middleware import EventPayloadSizeLimitMiddleware

app = FastAPI(
    title="Webhook Delivery Platform",
    description="A reliable multi-tenant webhook delivery service",
    version="1.0.0"
)
app.add_middleware(EventPayloadSizeLimitMiddleware)
app.include_router(tenants_router)
app.include_router(endpoints_router)
app.include_router(events_router)


@app.get("/")
def root():
    return {
        "message": "Webhook Delivery Platform is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "webhook-delivery-platform"
    }