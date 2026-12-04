# Webhook Delivery Platform

A multi-tenant webhook delivery system designed
for reliable asynchronous event delivery.

## Tech Stack

- Python
- FastAPI
- PostgreSQL
- Redis Streams
- Docker
- Next.js

## Current Progress

Day 1:
- FastAPI application initialized.
- Health endpoint implemented.
- PostgreSQL and Redis configured.
- Basic automated tests added.
- GitHub Actions CI configured.

## Run Locally

Start infrastructure:

docker compose up -d

Start backend:

uvicorn app.main:app --reload

Run tests:

pytest -v