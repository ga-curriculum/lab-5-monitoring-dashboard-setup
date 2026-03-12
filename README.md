# Lab 5: Monitoring Dashboard Setup
**Course:** AI Systems Engineering & Reliability  
**Unit:** 2 — Observability and Operations  
**Week:** 3, Class 5  
**Lab Time:** 60 minutes  

---

## Scenario Continuation: NovaMart AI Recommendation Engine

You have mapped NovaMart's architecture (Lab 1), provisioned its AWS infrastructure (Lab 2), containerised its services (Lab 3), and formalised its reliability targets (Lab 4). The system is running — but you can only manage what you can observe.

In this lab you deploy a full observability stack alongside the NovaMart ML API:
**Prometheus** collects metrics by scraping the API every 15 seconds, and **Grafana**
visualises those metrics in real-time dashboards. You will also analyse 7 days of
structured application logs to detect three anomalies that metrics alone would miss.

---

## Lab Format

> **This lab uses two formats:**
>
> **Docker Compose stack** — the primary deliverable. Tasks 1–4 use `docker compose`
> to run the Prometheus + Grafana + ML API stack and build dashboard panels in Grafana.
>
> **Python notebook** — the analytical component. `lab5_log_analysis_problems.ipynb`
> covers structured log parsing and anomaly detection using pre-generated log data.

---

## Lab Objectives

By the end of this lab you will be able to:
- Instrument a Python API with Prometheus metrics (Counter, Histogram, Gauge)
- Configure Prometheus scrape targets in `prometheus.yml`
- Connect Grafana to Prometheus and build dashboard panels using PromQL
- Parse structured JSON logs to identify error spikes, traffic anomalies, and confidence drift

---

## Deliverables

| # | Deliverable | Format |
|---|------------|--------|
| 1 | Running Prometheus + Grafana stack | Screenshot of Prometheus Targets page showing `UP` status |
| 2 | Grafana dashboard with 2 custom panels | Screenshot of completed dashboard |
| 3 | Completed log analysis notebook | `lab5_log_analysis_problems.ipynb` |

---

## File Structure

```
lab5/
├── README.md
├── requirements.txt                           ← Python deps for notebook
├── lab5_log_analysis_problems.ipynb
├── lab5_log_analysis_solutions.ipynb          ← instructor only
├── starter/
│   ├── docker-compose.yml                     ← full observability stack
│   ├── ml_api/
│   │   ├── Dockerfile
│   │   ├── app.py                             ← instrumented FastAPI + /metrics
│   │   └── requirements.txt
│   ├── prometheus/
│   │   └── prometheus.yml                     ← scrape config (Tasks 1–2)
│   └── grafana/
│       ├── provisioning/
│       │   ├── datasources/prometheus.yml     ← auto-configures Prometheus datasource
│       │   └── dashboards/dashboard.yml       ← dashboard file provider
│       └── dashboards/
│           └── novamart_overview.json         ← starter dashboard (3 panels provided)
└── data/
    └── app_logs.jsonl                         ← 7 days of structured ML API logs
```

---

## Environment Setup

### Step 1 — Ensure Docker Desktop is Running

Docker Desktop was installed in Lab 3. Verify it is running:

```bash
docker compose version
```

### Step 2 — Install Python Dependencies (for the notebook)

```bash
pip install -r requirements.txt
```

---

## Docker Compose Task Overview

Work inside `starter/` for all Docker commands:

```bash
cd starter/
docker compose up --build
```

Once the stack is healthy, access points:

| Service | URL | Credentials |
|---------|-----|-------------|
| ML API | http://localhost:8000 | — |
| ML API `/metrics` | http://localhost:8000/metrics | — |
| Prometheus | http://localhost:9090 | — |
| Grafana | http://localhost:3000 | admin / novamart |

> **Read the `/metrics` endpoint first.** Visit http://localhost:8000/metrics in your
> browser before opening Grafana. You will see the raw Prometheus text format —
> this is exactly what Prometheus is scraping every 15 seconds.

---

## Lab Tasks

### Task 1 — Verify Prometheus is Scraping the ML API

1. Open Prometheus at http://localhost:9090
2. Navigate to **Status → Targets**
3. Confirm `novamart_ml_api` shows state **UP**

If the target is DOWN, check `docker compose logs novamart_ml_api` for startup errors.

### Task 2 — Add a Second Scrape Job

Open `starter/prometheus/prometheus.yml` and complete the TODO at the bottom of the file.
Add a second scrape job for `novamart_feature_pipeline` as described in the comments.

After saving, restart Prometheus:
```bash
docker compose restart prometheus
```

Verify the new target appears in Prometheus → Status → Targets.

### Task 3 — Explore the Starter Dashboard in Grafana

1. Open Grafana at http://localhost:3000 (admin / novamart)
2. Navigate to **Dashboards → NovaMart ML API Overview**
3. The starter dashboard has three pre-built panels:
   - Inference Latency (p50 and p99)
   - HTTP Error Rate gauge
   - Request Rate by Endpoint

Spend 5 minutes reading the PromQL queries in each panel by clicking the panel's
**Edit** button (three-dot menu → Edit). You do not need to modify these panels.

### Task 4 — Add Two Custom Dashboard Panels

Add the following two panels to the NovaMart dashboard. Use **Add → Visualisation**
in the Grafana dashboard editor.

**Panel A — Prediction Confidence Gauge**

- Visualization type: **Gauge**
- PromQL query:
  ```promql
  novamart_prediction_confidence
  ```
- Display name: `Model Confidence`
- Thresholds: Green above 0.80, Yellow 0.70–0.80, Red below 0.70
- Unit: `None` (score from 0 to 1)

**Panel B — Total Request Counter**

- Visualization type: **Stat**
- PromQL query:
  ```promql
  sum(novamart_requests_total)
  ```
- Display name: `Total Requests Served`
- Unit: `short`

Save the dashboard. Take a screenshot showing all five panels.

---

## Key Concepts: Prometheus Metric Types

| Type | Behaviour | AI Example |
|------|-----------|-----------|
| **Counter** | Only increases | Total inference requests served |
| **Gauge** | Goes up and down | Current mean prediction confidence |
| **Histogram** | Records value distribution | Inference latency (enables p50/p99 queries) |

The `ml_api/app.py` file uses all three types with inline comments — read it to see
how each is implemented.

---

## Important: Grafana Datasource URL

Inside a Docker network, containers reference each other **by service name**, not by
`localhost`. The Grafana datasource is pre-configured to use `http://prometheus:9090`.
If you ever add a datasource manually, use the service name — `http://localhost:9090`
would point back at the Grafana container itself and fail.

This configuration lives in `starter/grafana/provisioning/datasources/prometheus.yml`
and is applied automatically on first boot.
