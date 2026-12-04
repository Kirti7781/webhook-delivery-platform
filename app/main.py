from fastapi import FastAPI

app = FastAPI(
    title="Webhook Delivery Platform",
    description="A reliable multi-tenant webhook delivery service",
    version="1.0.0"
)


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