from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from enum import Enum
from datetime import datetime
from uuid import uuid4
import time

# Prometheus metrics
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from starlette.responses import Response

app = FastAPI(
    title="VerificaID API",
    description="API de verificación de identidad digital - Plataforma de auto-integración",
    version="2.0.0",
)

# ── Prometheus Metrics ──
REQUEST_COUNT = Counter(
    "verificaid_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status_code"]
)
REQUEST_LATENCY = Histogram(
    "verificaid_request_duration_seconds",
    "Request latency in seconds",
    ["method", "endpoint"]
)
ACTIVE_REQUESTS = Gauge(
    "verificaid_active_requests",
    "Number of active requests"
)
VERIFICATIONS_CREATED = Counter(
    "verificaid_verifications_created_total",
    "Total verifications created",
    ["document_type", "country_code"]
)
VERIFICATIONS_BY_STATUS = Gauge(
    "verificaid_verifications_by_status",
    "Current verifications by status",
    ["status"]
)


@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    if request.url.path == "/metrics":
        return await call_next(request)

    ACTIVE_REQUESTS.inc()
    start_time = time.time()

    response = await call_next(request)

    duration = time.time() - start_time
    ACTIVE_REQUESTS.dec()

    REQUEST_COUNT.labels(
        method=request.method,
        endpoint=request.url.path,
        status_code=response.status_code
    ).inc()
    REQUEST_LATENCY.labels(
        method=request.method,
        endpoint=request.url.path
    ).observe(duration)

    return response


class VerificationStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    APPROVED = "approved"
    REJECTED = "rejected"


class VerificationRequest(BaseModel):
    document_type: str
    country_code: str
    client_id: str


class VerificationResponse(BaseModel):
    verification_id: str
    status: VerificationStatus
    document_type: str
    country_code: str
    client_id: str
    created_at: str


# In-memory store
verifications: dict[str, VerificationResponse] = {}


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "verificaid-api",
        "version": "2.0.0",
        "timestamp": datetime.utcnow().isoformat(),
    }


@app.get("/metrics")
def metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/api/v1/verifications", response_model=VerificationResponse, status_code=201)
def create_verification(request: VerificationRequest):
    if not request.document_type or not request.country_code:
        raise HTTPException(status_code=400, detail="document_type and country_code are required")

    verification_id = str(uuid4())
    verification = VerificationResponse(
        verification_id=verification_id,
        status=VerificationStatus.PENDING,
        document_type=request.document_type,
        country_code=request.country_code,
        client_id=request.client_id,
        created_at=datetime.utcnow().isoformat(),
    )
    verifications[verification_id] = verification

    VERIFICATIONS_CREATED.labels(
        document_type=request.document_type,
        country_code=request.country_code
    ).inc()
    VERIFICATIONS_BY_STATUS.labels(status="pending").inc()

    return verification


@app.get("/api/v1/verifications/{verification_id}", response_model=VerificationResponse)
def get_verification(verification_id: str):
    if verification_id not in verifications:
        raise HTTPException(status_code=404, detail="Verification not found")
    return verifications[verification_id]


@app.get("/api/v1/verifications")
def list_verifications(client_id: str | None = None):
    results = list(verifications.values())
    if client_id:
        results = [v for v in results if v.client_id == client_id]
    return {"verifications": results, "total": len(results)}
