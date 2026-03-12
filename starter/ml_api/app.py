"""
NovaMart Model API — Instrumented with Prometheus Metrics
Lab 5: Monitoring Dashboard Setup

This API exposes a /metrics endpoint that Prometheus scrapes every 15 seconds.
Three metric types are demonstrated:
  - Counter:   novamart_requests_total (tracks cumulative request counts)
  - Histogram: novamart_inference_latency_seconds (tracks latency distribution)
  - Gauge:     novamart_prediction_confidence (tracks current confidence score)

These map directly to the lecture's three pillars — this service emits the
*metrics* pillar. Logs are written to stdout (collected by Docker) and represent
the *logs* pillar. Traces (the third pillar) would require OpenTelemetry
instrumentation, which is outside the scope of this lab.
"""

import os
import time
import random
from fastapi import FastAPI, Request, Response
from prometheus_client import (
    Counter, Histogram, Gauge,
    generate_latest, CONTENT_TYPE_LATEST
)

app = FastAPI(title="NovaMart Recommendation API — Instrumented")

MODEL_VERSION = os.getenv("MODEL_VERSION", "v1.0")
ENVIRONMENT   = os.getenv("ENVIRONMENT", "lab")

# ── Prometheus Metrics ────────────────────────────────────────────────────────

# Counter: only ever increases — total requests served, broken out by endpoint and status
REQUEST_COUNTER = Counter(
    "novamart_requests_total",
    "Total HTTP requests to the NovaMart ML API",
    ["endpoint", "method", "status"]
)

# Histogram: records the distribution of values — use for latency to get p50/p95/p99
LATENCY_HISTOGRAM = Histogram(
    "novamart_inference_latency_seconds",
    "Model inference request latency in seconds",
    ["endpoint"],
    buckets=[0.01, 0.025, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 5.0]
)

# Gauge: can go up or down — use for current state measurements
CONFIDENCE_GAUGE = Gauge(
    "novamart_prediction_confidence",
    "Current mean prediction confidence score (last 100 requests)",
    ["model_version"]
)

# Initialise the gauge at a baseline
CONFIDENCE_GAUGE.labels(model_version=MODEL_VERSION).set(0.88)

# Running window for confidence score (last 100 predictions)
_confidence_window = []


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    """Health check endpoint — also scraped by Prometheus."""
    start = time.time()
    result = {"status": "healthy", "model_version": MODEL_VERSION, "environment": ENVIRONMENT}
    latency = time.time() - start

    LATENCY_HISTOGRAM.labels(endpoint="/health").observe(latency)
    REQUEST_COUNTER.labels(endpoint="/health", method="GET", status="200").inc()
    return result


@app.get("/recommend/{user_id}")
def recommend(user_id: str, n: int = 5):
    """
    Generate n product recommendations for a user.
    Simulates variable inference latency and confidence scores.
    """
    start = time.time()

    # Simulate inference time (variable — some requests are slower)
    inference_delay = max(0.015, random.gauss(0.085, 0.025))
    time.sleep(inference_delay)

    # Simulate occasional errors (2% of requests)
    if random.random() < 0.02:
        latency = time.time() - start
        LATENCY_HISTOGRAM.labels(endpoint="/recommend").observe(latency)
        REQUEST_COUNTER.labels(endpoint="/recommend", method="GET", status="500").inc()
        return Response(content='{"error": "Internal model error"}', status_code=500,
                        media_type="application/json")

    # Generate recommendations with a confidence score
    products = [f"PROD-{random.randint(1000, 9999)}" for _ in range(n)]
    confidence = max(0.0, min(1.0, random.gauss(0.88, 0.07)))

    # Update confidence gauge using a rolling window
    _confidence_window.append(confidence)
    if len(_confidence_window) > 100:
        _confidence_window.pop(0)
    CONFIDENCE_GAUGE.labels(model_version=MODEL_VERSION).set(
        sum(_confidence_window) / len(_confidence_window)
    )

    latency = time.time() - start
    LATENCY_HISTOGRAM.labels(endpoint="/recommend").observe(latency)
    REQUEST_COUNTER.labels(endpoint="/recommend", method="GET", status="200").inc()

    return {
        "user_id": user_id,
        "model_version": MODEL_VERSION,
        "confidence": round(confidence, 4),
        "recommendations": products,
    }


@app.get("/metrics")
def metrics():
    """
    Prometheus scrape endpoint.
    Prometheus pulls this endpoint every 15 seconds (configured in prometheus.yml).
    Returns all metric values in the Prometheus text exposition format.

    Try visiting http://localhost:8000/metrics in your browser to see the raw data
    that Prometheus is collecting.
    """
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/metrics/pipeline")
def pipeline_metrics():
    """
    Stub endpoint for the feature pipeline metrics scrape job.
    Used in Task 2 of the Prometheus config exercise.
    In a real system this would be a separate service.
    """
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
